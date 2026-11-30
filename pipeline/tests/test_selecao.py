import unittest

from selecao import Selecao


class SelecaoTests(unittest.TestCase):
    def setUp(self):
        self.s = Selecao()
        self.s.nomes = {21: "Miss Fortune", 16: "Soraka", 202: "Jhin", 8: "Vladimir", 45: "Veigar"}

    def sessao(self):
        return {
            "localPlayerCellId": 7,
            "myTeam": [
                {"cellId": 7, "championId": 21, "championPickIntent": 0, "assignedPosition": "bottom"},
                {"cellId": 8, "championId": 16, "championPickIntent": 0, "assignedPosition": "utility"},
            ],
            "theirTeam": [{"cellId": 1, "championId": 202}, {"cellId": 2, "championId": 8}],
            "actions": [[{"actorCellId": 7, "type": "pick", "championId": 21, "completed": True}]],
            "bans": {"myTeamBans": [0], "theirTeamBans": [0]},
        }

    def test_interpreta_campeao_posicao_e_times_sem_nomes_de_jogador(self):
        e = self.s.interpretar(self.sessao())
        self.assertEqual(e["campeao"], "Miss Fortune")
        self.assertEqual(e["posicao"], "bot")
        self.assertTrue(e["travado"])
        self.assertEqual(e["aliados"], ["Miss Fortune", "Soraka"])
        self.assertEqual(e["inimigos"], ["Jhin", "Vladimir"])
        resumo = self.s.resumo(e)
        self.assertIn("campeão travado: Miss Fortune", resumo)
        self.assertNotIn("cellId", resumo)

    def test_hover_aparece_sem_fingir_que_esta_travado(self):
        j = self.sessao()
        j["myTeam"][0]["championId"] = 0
        j["actions"] = [[{"actorCellId": 7, "type": "pick", "championId": 45,
                           "completed": False, "isInProgress": True}]]
        e = self.s.interpretar(j)
        self.assertEqual(e["campeao"], "Veigar")
        self.assertFalse(e["travado"])
        self.assertIn("campeão considerado: Veigar", self.s.resumo(e))

    def test_picks_inimigos_nao_disparam_nova_fala_sozinhos(self):
        a = self.s.interpretar(self.sessao())
        j = self.sessao()
        j["theirTeam"].append({"cellId": 3, "championId": 45})
        b = self.s.interpretar(j)
        self.assertEqual(a["chave"], b["chave"])


if __name__ == "__main__":
    unittest.main()
