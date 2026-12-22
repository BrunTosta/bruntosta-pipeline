"""22/12: Flash, morte e kill têm de chegar na Rita mesmo com a trava de limite cheia (na live: 0 de 124)."""
import asyncio, sys, time, unittest, collections
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import coach_live as c


class Sessao:
    def __init__(self): self.t = []
    async def send_client_content(self, turns, turn_complete): self.t.append(turns)


def rita(voz_ate=0.0, gasto=0):
    C = next(v for v in vars(c).values() if isinstance(v, type) and "_contar_lance" in vars(v))
    o = object.__new__(C); o.sessao = Sessao(); o.alto = NS(falando=False); o.rito_gerando = False
    o.ultima_voz_bruno = 0.0; o.falas_tocadas = []; o.partida = NS(eu={}, dados=None, gt=100)
    o.gasto = collections.deque([(time.time(), gasto)]); o.novos_recentes = collections.deque([2000] * 5)
    return o


class T(unittest.TestCase):
    def setUp(self):
        self.ev = []; self._e = c.evento; c.evento = lambda t, **k: self.ev.append((t, k))
    def tearDown(self): c.evento = self._e
    def manda(self, o, fatos): asyncio.run(o._contar_lance(fatos, [("depois", b"x")], time.time()))

    def test_morte_com_trava_cheia_vai_so_texto(self):
        o = rita(gasto=10 ** 6); self.manda(o, [("RIOT", "VOCÊ morreu para o campeão inimigo Olaf.")])
        self.assertEqual(len(o.sessao.t), 1); p = o.sessao.t[0].parts
        self.assertEqual(len(p), 1); self.assertIn("Olaf", p[0].text); self.assertNotIn("Imagens, nesta ordem", p[0].text)

    def test_flash_com_folga_leva_imagem(self):
        o = rita(); o._feitico = lambda t: "Flash"; self.manda(o, [("HUD", "D")])
        self.assertEqual(len(o.sessao.t[0].parts), 2); self.assertIn("Flash", o.sessao.t[0].parts[0].text)

    def test_reacao_nao_vai_pro_juiz_e_segura_o_chat(self):
        o = rita(); self.manda(o, [("RIOT", "VOCÊ pegou a kill no campeão inimigo Ezreal.")])
        self.assertLess(time.time() - o.turno_pedido_t, 12); self.assertGreater(o.lance_ate, time.time())

    def test_ocupada_o_tempo_todo_desiste_e_solta_o_chat(self):
        o = rita(); o.alto.falando = True; self.manda(o, [("HUD", "R")])
        self.assertEqual(o.sessao.t, []); self.assertEqual(o.lance_ate, 0.0)


if __name__ == "__main__":
    unittest.main()
