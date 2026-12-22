"""22/12: barramento local do chat, isolamento dos workers e teto da cota do YouTube."""
import json, os, sys, tempfile, threading, time, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import barramento_chat as bc, workers_chat as wc, chat_twitch_kick as tk
from chat_youtube import ChatYouTube


def msg(i, texto="oi", rede="twitch"):
    return {"id": f"{i}", "autor": "ana", "texto": texto, "t": time.time(), "origem": rede}


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); self.arq = Path(self.d.name) / "c.db"; self.b = bc.Barramento(self.arq)
    def tearDown(self): self.b.con.close(); self.d.cleanup()


class Bus(Base):
    def cliente(self, nome="rita"):
        r = []; c = bc.ClienteChat(nome, r.extend, barramento=self.b, reabrir=False); c.n = self.b.comecar(nome); return c, r
    def test_repetida_entra_uma_vez(self):
        rec, _ = wc.publicador(self.b, "tiktok"); rec([msg("a")]); rec([msg("a")]); rec([msg("b")])
        self.assertEqual(len(self.b.mensagens(60)), 2)
    def test_mesmo_id_em_redes_diferentes_nao_se_anula(self):
        wc.publicador(self.b, "twitch")[0]([msg("1")]); wc.publicador(self.b, "kick")[0]([msg("1")]); self.assertEqual(len(self.b.mensagens(60)), 2)
    def test_dois_leitores_recebem_tudo(self):
        c1, r1 = self.cliente("rita"); c2, r2 = self.cliente("painel"); wc.publicador(self.b, "twitch")[0]([msg("a"), msg("b")]); c1.passo(); c2.passo()
        self.assertEqual((len(r1), len(r2)), (2, 2))
    def test_reabrir_continua_de_onde_parou(self):
        rec = wc.publicador(self.b, "twitch")[0]; c, r = self.cliente(); rec([msg("a")]); c.passo(); rec([msg("b")])
        c2, r2 = self.cliente(); c2.passo(); self.assertEqual([m["id"] for m in r2], ["b"])
    def test_reabrir_nao_traz_mensagem_velha(self):
        wc.publicador(self.b, "twitch")[0]([msg("velha")]); self.b._x("UPDATE eventos SET t=t-600"); c, r = self.cliente(); c.passo(); self.assertEqual(r, [])
    def test_erro_na_rita_nao_perde_mensagem(self):
        c, _ = self.cliente(); wc.publicador(self.b, "twitch")[0]([msg("a")])
        def quebra(ms): raise RuntimeError
        c.ao_receber = quebra; self.assertRaises(RuntimeError, c.passo); r = []; c.ao_receber = r.extend; c.passo(); self.assertEqual(len(r), 1)
    def test_quatro_redes_escrevendo_juntas(self):
        def escreve(rede):
            b = bc.Barramento(self.arq); f = wc.publicador(b, rede)[0]; [f([msg(i, rede=rede)]) for i in range(150)]; b.con.close()
        c, r = self.cliente(); ts = [threading.Thread(target=escreve, args=(x,)) for x in wc.REDES]; [t.start() for t in ts]
        while any(t.is_alive() for t in ts): c.passo()
        while c.passo(): pass
        self.assertEqual(len(r), 600); self.assertEqual(len({(m["origem"], m["id"]) for m in r}), 600)
    def test_chaves_nao_vao_para_os_workers(self):
        e = wc.ambiente_limpo({"GEMINI_API_KEY": "x", "RIOT_TOKEN": "x", "OBS_SENHA": "x", "PATH": "p"}); self.assertEqual(e, {"PATH": "p"})


class Twitch(unittest.TestCase):
    def test_le_com_e_sem_tags(self):
        self.assertEqual(tk.ler_privmsg("@badge-info=;id=ab-1;mod=0 :ze!ze@ze.tmi.twitch.tv PRIVMSG #bruntosta :oi : tudo bem?"), ("ze", "oi : tudo bem?", "ab-1"))
        self.assertEqual(tk.ler_privmsg(":ze!ze@x PRIVMSG #bruntosta :oi"), ("ze", "oi", None))


class Cota(Base):
    def simula(self, horas, parado):
        """Uma live inteira em relógio falso, contando leituras + espectadores + procura."""
        self.t = 1797940000.0; c = bc.CotaYouTube(self.b, agora=lambda: self.t); fim = self.t + horas * 3600; esp = proc = 0; pausas = []
        while self.t < fim:
            if c.acabou(): return None, pausas
            if self.t - proc > 300: proc = self.t; c.gastar(1)
            if self.t - esp > 30: esp = self.t; c.gastar(1)
            c.gastar(5, chat=True); p = c.espera(parado); pausas.append(p); self.t += p
        return c.b._x("SELECT SUM(usado) FROM cota")[0][0], pausas
    def test_live_de_6h30_com_chat_sem_parar_cabe_no_teto(self):
        u, p = self.simula(6.5, 0); self.assertIsNotNone(u); self.assertLessEqual(u, 6500); self.assertEqual(p[0], 10); self.assertLess(max(p), 40); print("cheio:", u, "maior pausa", round(max(p)))
    def test_chat_parado_gasta_menos(self):
        u, p = self.simula(6.5, 2000); self.assertLess(u, 5500); self.assertGreaterEqual(min(p), 30); print("parado:", u)
    def test_conta_sobrevive_a_reabrir(self):
        bc.CotaYouTube(self.b).gastar(6499); self.assertTrue(bc.CotaYouTube(bc.Barramento(self.arq)).acabou())
    def test_renova_a_meia_noite_do_pacifico(self):
        from datetime import datetime, timezone
        c = bc.CotaYouTube(self.b, agora=lambda: datetime(2026, 12, 22, 18, 0, tzinfo=timezone.utc).timestamp()); self.assertAlmostEqual(c.renova_em() / 3600, 14, delta=0.1)
    def test_chat_ativo_e_lido_mais(self):
        a, b = {"n": "a"}, {"n": "b", "msg_t": time.time()}; v = [ChatYouTube._escolhe([a, b], i)["n"] for i in range(16)]
        self.assertGreaterEqual(v.count("b"), 12); self.assertGreaterEqual(v.count("a"), 2)


class Sai(Exception): pass


class WebFalso:
    """Página do YouTube de mentira: cada item de `passos` é o que ler() devolve (ou a exceção que levanta)."""
    def __init__(self, passos, historico=(), ids=("v1",)): self.p, self.h, self.ids, self.abriu = list(passos), list(historico), list(ids), 0
    def lives(self): return self.ids
    def assistindo(self, v): return 3
    def abrir(self, v): self.abriu += 1; return "c", list(self.h)
    def ler(self, c):
        if not self.p: raise Sai
        x = self.p.pop(0)
        if isinstance(x, Exception): raise x
        return x


class YouTubeSemApi(unittest.TestCase):
    def setUp(self):
        import chat_youtube as cy
        self.cy, self.d = cy, tempfile.TemporaryDirectory(ignore_cleanup_errors=True); self.velho = cy.FEED, cy.ESPECTADORES
        cy.FEED, cy.ESPECTADORES = Path(self.d.name) / "f.jsonl", Path(self.d.name) / "e.json"
        self.r, self.st = [], []; self.c = ChatYouTube(self.r.extend, self.st.append)
    def tearDown(self): self.cy.FEED, self.cy.ESPECTADORES = self.velho; self.d.cleanup()
    def le(self, web, monkey=None):
        import chat_youtube_web as w; orig = w.ChatWeb; w.ChatWeb = lambda: web
        try: return self.c._ler_pagina(web, dormir=lambda s: None)
        finally: w.ChatWeb = orig
    def m(self, i, atraso=0): return {**msg(i), "t": time.time() - atraso}
    def test_entrega_uma_vez_e_guarda_espectadores(self):
        self.le(WebFalso([("c", 5, [self.m("a")]), ("c", 5, [self.m("a"), self.m("b")])]))
        self.assertEqual([m["id"] for m in self.r], ["a", "b"]); self.assertEqual(json.loads(self.cy.ESPECTADORES.read_text())["n"], 3)
    def test_historico_antigo_nao_volta_mas_o_recente_sim(self):
        self.le(WebFalso([], historico=[self.m("velha", 900), self.m("nova", 20)])); self.assertEqual([m["id"] for m in self.r], ["nova"])
    def test_falha_curta_recupera_sem_reserva_e_sem_perder(self):
        web = WebFalso([("c", 5, [self.m("a", 10)]), ConnectionError("x"), ("c", 5, [self.m("c")])], historico=[]); self.r.clear()
        orig = web.abrir; web.abrir = lambda v: (orig(v), ("c", [self.m("b", 5)] if web.abriu == 2 else []))[1]
        self.le(web); self.assertEqual([m["id"] for m in self.r], ["a", "b", "c"])
    def test_formato_mudou_chama_reserva_10_min(self):
        from chat_youtube_web import FormatoMudou
        self.assertEqual(self.le(WebFalso([FormatoMudou("x")] * 4)), 600); self.assertIn("reserva", self.st[-1])
    def test_bloqueio_para_na_hora_e_espera_30_min(self):
        from chat_youtube_web import Bloqueado
        w = WebFalso([Bloqueado("429"), ("c", 5, [self.m("z")])]); self.assertEqual(self.le(w), 1800); self.assertEqual(self.r, [])
    def test_tipos_da_pagina(self):
        from chat_youtube_web import mensagem
        def it(nome, **k): return {nome: {"id": "x", "authorName": {"simpleText": "@ze"}, "timestampUsec": "1000000", **k}}
        a = mensagem(it("liveChatTextMessageRenderer", message={"runs": [{"text": "oi "}, {"emoji": {"emojiId": "😂"}}]})); self.assertEqual((a["texto"], a["t"], a["super"]), ("oi 😂", 1.0, False))
        s = mensagem(it("liveChatPaidMessageRenderer", purchaseAmountText={"simpleText": "R$ 5,00"}, message={"runs": [{"text": "boa"}]})); self.assertTrue(s["super"]); self.assertIn("R$ 5,00", s["texto"])
        self.assertTrue(mensagem(it("liveChatMembershipItemRenderer"))["membro_novo"])
        dono = it("liveChatTextMessageRenderer", message={"runs": [{"text": "eu"}]}, authorBadges=[{"liveChatAuthorBadgeRenderer": {"icon": {"iconType": "OWNER"}}}]); self.assertIsNone(mensagem(dono))
        self.assertIsNone(mensagem({"liveChatNovidadeRenderer": {"id": "y"}}))
    def test_caminho_normal_nao_toca_na_api(self):
        fonte = (Path(self.cy.__file__).parent / "chat_youtube_web.py").read_text(encoding="utf-8")
        for p in ("googleapiclient", "token.json", "liveChatMessages"): self.assertNotIn(p, fonte)


if __name__ == "__main__": unittest.main()
