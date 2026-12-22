"""22/12 (Bruno: "tô ganhando presente e a Rita não agradece"): presente nunca fica preso na trava nem se perde."""
import asyncio, json, os, sys, tempfile, threading, time, types, unittest
from datetime import datetime
from pathlib import Path
from unittest import mock
os.environ["COACH_LIVE_BARRAMENTO"] = "0"; os.environ["COACH_CHAT_PASTA"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import coach_live as cl, diretor_chat as dc
Rita = next(c for c in vars(cl).values() if isinstance(c, type) and "cuidar_youtube" in vars(c))
G = lambda i="g1", autor="Jamal", t=None, tipo="presente": {"id": i, "autor": autor, "nome": autor, "texto": "mandou 1x Rose de presente", "t": t or time.time(), "super": tipo == "presente", "tipo": tipo, "membro_novo": False, "moderador": False, "origem": "tiktok"}
C = lambda i="c1", autor="Jamal": {**G(i, autor, tipo="comentario"), "texto": "boa noite galera"}


class T(unittest.TestCase):
    def test_trava(self):   # os números reais do Heart Me: 65.580 no minuto + 12.297 previstos
        s = types.SimpleNamespace(novos_recentes=[11697] * 3, tokens_minuto=lambda: 65580, trava_log=time.time())
        self.assertFalse(Rita.cabe_fala_auto(s, folga=cl.FOLGA_CHAT)); self.assertTrue(Rita.cabe_fala_auto(s, folga=cl.FOLGA_PRESENTE))
    def test_nao_vira_comentario(self):
        f = dc.DiretorChat().agrupar([C(), G(), C("c2")]); self.assertEqual([m["tipo"] for m in f], ["comentario", "presente"])
        self.assertEqual(len(dc.DiretorChat().agrupar([G("a"), G("b")])), 1)
    def test_cortado_volta_ate_tocar(self):
        d = dc.DiretorChat(); m = G()
        for _ in range(2):
            d.despachado(m, "rito"); m = d.resultado("rito", False, "cortada"); self.assertIsNotNone(m)
        d.despachado(m, "rito"); self.assertIsNone(d.resultado("rito", True))
        d.despachado(C(), "rito"); self.assertIsNone(d.resultado("rito", False, "cortada"))   # comentário comum não volta
    def test_bruno_agradecer_nao_cala_a_rita(self):
        self.assertEqual(dc.DiretorChat().bruno_leu("ele mandou rose de presente", [G()]), [])
    def test_reabriu_recupera_so_o_nao_agradecido(self):
        with tempfile.TemporaryDirectory() as p:
            h = datetime.fromtimestamp(time.time() - 300).isoformat(timespec="milliseconds")
            L = [{"hora": h, "tipo": "chat_recebido", "id": i, "autor": "Jamal", "texto": t, "origem": "tiktok"} for i, t in (("g1", G()["texto"]), ("g2", G()["texto"]), ("c1", "oi"))]
            L.append({"hora": h, "tipo": "chat_respondido", "id": "g1", "ids": ["g1"], "autor": "Jamal", "pergunta": G()["texto"]})
            Path(p, f"eventos_{time.strftime('%Y%m%d')}_000000.jsonl").write_text("\n".join(json.dumps(x) for x in L), encoding="utf-8")
            s = types.SimpleNamespace(yt_fila=[], _yt_ja_respondidas=lambda: set()); s._yt_recebido = s.yt_fila.extend
            with mock.patch.object(cl, "EVENTOS_DIR", Path(p)): Rita._recuperar_chat(s)
            self.assertEqual([(m["id"], m["tipo"]) for m in s.yt_fila], [("g2", "presente")])
    def test_ponta_a_ponta(self):   # Rita em partida, minuto cheio, Bruno falando quase sem parar há 12 s: agradece mesmo assim
        ditos = []
        s = mock.MagicMock(); s.yt_fila = [G(t=time.time() - 12)]; s.yt_trava = threading.Lock(); s.diretor = dc.DiretorChat(); s.yt_vistos = set()
        s.narrador = None; s.rito_gerando = False; s.alto.falando = False; s.DESPEDIDA = Rita.DESPEDIDA; s.novos_recentes = [11697] * 3; s.tokens_minuto = lambda: 65580
        s.trava_log = time.time(); s.ultima_yt = time.time(); s.ultima_voz_bruno = time.time() - 0.7; s._diretor_metricas_t = time.time(); s.lance_ate = time.time() + 60
        s.partida.gt = 900; s.ficha_usada = set(); s.yt_status = s.yt_status_dito = ""; s.pode_falar_automatico = lambda *a, **k: False
        async def fala(txt, folga=None):
            if Rita.cabe_fala_auto(s, folga=folga): ditos.append(txt); return True
            return False
        async def nada(*a, **k): return None
        s.falar_rito = fala; s.contexto_rito = nada; s._plateia = nada; s._saudar_tiktok = nada
        async def vai():
            t = asyncio.create_task(Rita.cuidar_youtube(s))
            for _ in range(40):
                await asyncio.sleep(0.1); s.ultima_voz_bruno = time.time() - 0.7
                if ditos: break
            t.cancel()
            try: await t
            except (asyncio.CancelledError, Exception) as e: self.erro = repr(e)
        falso = lambda n: type(n, (), {"__init__": lambda self, *a, **k: None, "iniciar": lambda self, *a, **k: None})
        mods = {m: types.SimpleNamespace(**{c: falso(c)}) for m, c in (("chat_youtube", "ChatYouTube"), ("chat_tiktok", "ChatTikTok"), ("chat_restream", "ChatRestream"), ("chat_twitch_kick", "ChatTwitchKick"), ("chat_instagram_tela", "ChatInstagramTela"))}
        with mock.patch.dict(sys.modules, mods), mock.patch.object(cl, "YT_CHAT", True), mock.patch.object(cl, "evento", lambda *a, **k: None), mock.patch.object(cl, "registrar", lambda *a, **k: None):
            asyncio.run(vai())
        self.assertEqual(len(ditos), 1, getattr(self, "erro", "")); self.assertIn("PRESENTE", ditos[0]); self.assertIn("Jamal", ditos[0])


if __name__ == "__main__": unittest.main()
