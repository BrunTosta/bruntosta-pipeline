"""22/12: cuidar_youtube da Rita recebe pelo barramento e, sem workers, volta aos leitores diretos."""
import asyncio, os, sys, tempfile, time, types, unittest
from pathlib import Path
from unittest import mock
_t = tempfile.mkdtemp(); os.environ["COACH_CHAT_PASTA"] = _t
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import barramento_chat as bc, coach_live as cl
Rita = next(c for c in vars(cl).values() if isinstance(c, type) and "cuidar_youtube" in vars(c))


class T(unittest.TestCase):
    def roda(self, workers):
        r, ent, ligou = [], [], []
        s = types.SimpleNamespace(_recuperar_chat=lambda: None, _vistos_carregar=lambda: None, _yt_recebido=r.extend, _tt_entrou=ent.append,
                                  yt_status="", yt_status_dito="", sessao=None, narrador=None)
        s._yt_status = lambda x: setattr(s, "yt_status", x); s._tt_status = lambda x: setattr(s, "tt_status", x)
        falso = lambda nome: type(nome, (), {"__init__": lambda self, *a, **k: None, "iniciar": lambda self, *a, **k: ligou.append(nome)})
        mods = {m: types.SimpleNamespace(**{c: falso(c)}) for m, c in (("chat_youtube", "ChatYouTube"), ("chat_tiktok", "ChatTikTok"), ("chat_restream", "ChatRestream"),
                                                                      ("chat_twitch_kick", "ChatTwitchKick"), ("chat_instagram_tela", "ChatInstagramTela"))}
        async def vai():
            t = asyncio.create_task(Rita.cuidar_youtube(s)); await asyncio.sleep(0.6)
            b = bc.Barramento(); b.publicar("youtube", "mensagem", {"id": f"m{time.time()}", "autor": "ana", "texto": "oi Rita", "t": time.time(), "origem": "youtube"})
            b.publicar("tiktok", "entrou", {"nome": "leo"}); b.publicar("youtube", "status", {"texto": "ligado"}); await asyncio.sleep(0.8); t.cancel()
            try: await t
            except (asyncio.CancelledError, Exception): pass
        with mock.patch.dict(sys.modules, mods), mock.patch.object(bc, "garantir_workers", lambda *a, **k: workers), mock.patch.object(bc, "workers_vivos", lambda b: True), mock.patch.object(cl, "YT_CHAT", True):
            asyncio.run(vai())
        if getattr(s, "barramento", None): s.barramento.parar.set()
        return s, r, ent, ligou
    def test_recebe_pelo_barramento(self):
        s, r, ent, ligou = self.roda(True); self.assertEqual([m["texto"] for m in r], ["oi Rita"]); self.assertEqual(ent, ["leo"]); self.assertEqual(s.yt_status, "ligado")
        self.assertFalse({"ChatYouTube", "ChatTikTok", "ChatTwitchKick"} & set(ligou)); self.assertIn("ChatInstagramTela", ligou)
    def test_sem_workers_le_direto(self):
        _, r, _, ligou = self.roda(False); self.assertTrue({"ChatYouTube", "ChatTikTok", "ChatTwitchKick"} <= set(ligou)); self.assertEqual(r, [])


if __name__ == "__main__": unittest.main()
