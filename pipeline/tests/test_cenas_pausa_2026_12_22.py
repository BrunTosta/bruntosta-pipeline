"""22/12: a cena Pausa não pode ficar no ar quando a partida começa (2h37 perdidas na live de 22/12)."""
import sys, types, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cenas_auto as ca


class ObsFalso:
    def __init__(self, cena): self.cena = cena; self.ws = None
    def req(self, tipo, dados=None):
        if tipo == "SetCurrentProgramScene": self.cena = dados["sceneName"]
        return {"currentProgramSceneName": self.cena}


def cenas(cena, ant):
    c = ca.Cenas.__new__(ca.Cenas); c.obs = ObsFalso(cena); c.fase_ant = ant; c.rec_nosso = False; c.parar_em = None; return c


class T(unittest.TestCase):
    def setUp(self): sys.modules["molduras_obs"] = types.SimpleNamespace(escreve=lambda *a: None)
    def tearDown(self): sys.modules.pop("molduras_obs", None)
    def test_pausa_sai_quando_a_partida_comeca(self):
        for fase, ant in (("GameStart", "ChampSelect"), ("InProgress", "ChampSelect"), ("InProgress", None)):
            c = cenas("Pausa", ant); c.fase_mudou(fase); self.assertEqual(c.obs.cena, "BrunTosta")
    def test_pausa_no_meio_do_jogo_fica(self):
        for fase, ant in (("InProgress", "GameStart"), ("Reconnect", "InProgress"), ("InProgress", "Reconnect")):
            c = cenas("Pausa", ant); c.fase_mudou(fase); self.assertEqual(c.obs.cena, "Pausa")
    def test_fora_da_partida_nao_mexe(self):
        c = cenas("Pausa", "Lobby"); c.fase_mudou("Matchmaking"); self.assertEqual(c.obs.cena, "Pausa")
    def test_outra_cena_do_bruno_e_respeitada(self):
        c = cenas("Camera", "ChampSelect"); c.fase_mudou("InProgress"); self.assertEqual(c.obs.cena, "Camera")


if __name__ == "__main__":
    unittest.main()
