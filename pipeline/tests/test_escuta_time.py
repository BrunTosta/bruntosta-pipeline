"""12/12: filtro do voice do time (escuta_time.py) e o que o coach faz com cada fala."""
import asyncio
import os
import sys
import time
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("COACH_LIVE_LOG", str(Path(__file__).resolve().parent / "_log_teste.json"))

from escuta_time import classificar  # noqa: E402


class Classificar(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(classificar("Baron now, everyone group mid."), "urgente")
        self.assertEqual(classificar("Careful, the enemy jungler is coming bot."), "urgente")
        self.assertEqual(classificar("Vamos al dragón, ahora, todos juntos."), "urgente")
        self.assertEqual(classificar("You are trash, report this jungle."), "flame")
        self.assertEqual(classificar("Nice weather today, I just had lunch with my family."), "papo")

    def test_descarta(self):
        for t in ("An ally has been slain.", "Double kill!", "Thanks for watching!", "Obrigado.", "lol", "",
                  "Welcome to Summoner's Rift.", "Um aliado foi abatido"):
            self.assertEqual(classificar(t), "", t)


class CoachTime(unittest.TestCase):
    """cuidar_time: urgente em outra língua vira fala; em português só contexto; xingamento vira um aviso só."""

    def _coach(self):
        import coach_live
        c = types.SimpleNamespace(falas=[], contextos=[], combate_ate=0.0, ultima_voz_bruno=0.0, rito_gerando=False,
                                  alto=types.SimpleNamespace(falando=False))

        async def falar_rito(texto, folga=None):
            c.falas.append(texto)
            return True

        async def contexto_rito(texto):
            c.contextos.append(texto)

        c.falar_rito, c.contexto_rito, c.cabe_fala_auto = falar_rito, contexto_rito, lambda *a, **k: True
        c._passar_time = types.MethodType(coach_live.Coach._passar_time, c)
        c.cuidar_time = types.MethodType(coach_live.Coach.cuidar_time, c)
        c.time_fila = asyncio.Queue()
        return c

    def _rodar(self, itens, segundos=0.5):
        c = self._coach()

        async def go():
            for it in itens:
                c.time_fila.put_nowait({"hora": time.time(), "prob": 1.0, "fonte": "x", **it})
            t = asyncio.create_task(c.cuidar_time())
            await asyncio.sleep(segundos)
            t.cancel()
        asyncio.run(go())
        return c

    def test_urgente_estrangeiro_fala(self):
        c = self._rodar([{"texto": "Baron now", "lingua": "en", "classe": "urgente"}])
        self.assertEqual(len(c.falas), 1)
        self.assertIn("Baron now", c.falas[0])

    def test_urgente_portugues_nao_fala(self):
        c = self._rodar([{"texto": "vamos no barão", "lingua": "pt", "classe": "urgente"}])
        self.assertEqual(c.falas, [])

    def test_flame_um_aviso(self):
        c = self._rodar([{"texto": "noob", "lingua": "en", "classe": "flame"}] * 5)
        self.assertEqual(c.falas, [])
        self.assertEqual(len(c.contextos), 1)


if __name__ == "__main__":
    unittest.main()
