import unittest
from unittest.mock import patch

from partida import Partida


def jogador(nome, campeao, time, itens=None):
    return {
        "riotIdGameName": nome,
        "riotId": f"{nome}#EUW",
        "summonerName": nome,
        "championName": campeao,
        "team": time,
        "items": itens or [],
        "scores": {"kills": 0, "deaths": 0, "assists": 0, "creepScore": 0},
        "isDead": False,
        "position": "MIDDLE",
    }


class PartidaFatosTests(unittest.TestCase):
    def setUp(self):
        self.eu = jogador("Bruno", "Veigar", "ORDER")
        self.aliado = jogador("Aliado", "Malphite", "ORDER")
        self.inimigo = jogador("Inimigo", "Kai'Sa", "CHAOS")
        self.p = Partida()
        self.p.dados = {"allPlayers": [self.eu, self.aliado, self.inimigo],
                        "activePlayer": {"currentGold": 500}}
        self.p.eu = self.eu
        self.p.meu_nick = "Bruno"
        self.p.meu_time = "ORDER"

    def test_torre_usa_o_dono_da_estrutura(self):
        inimiga = self.p._interpretar({"EventName": "TurretKilled", "TurretKilled": "Turret_T2_L_03_A",
                                       "KillerName": "Bruno"})[0]
        nossa = self.p._interpretar({"EventName": "TurretKilled", "TurretKilled": "Turret_T1_R_03_A",
                                     "KillerName": "Inimigo"})[0]
        self.assertIn("time inimigo", inimiga)
        self.assertIn("NOSSO time", nossa)

    def test_torre_ambigua_nao_e_narrada(self):
        texto, importancia, _ = self.p._interpretar({"EventName": "TurretKilled", "TurretKilled": "torre_sem_time",
                                                     "KillerName": "objeto_desconhecido"})
        self.assertEqual(importancia, 0)
        self.assertIn("não narre", texto)

    def test_eliminacao_fala_campeao_e_lado(self):
        aliado_morre = self.p._interpretar({"EventName": "ChampionKill", "VictimName": "Aliado",
                                            "KillerName": "Inimigo", "Assisters": []})[0]
        inimigo_morre = self.p._interpretar({"EventName": "ChampionKill", "VictimName": "Inimigo",
                                             "KillerName": "Aliado", "Assisters": []})[0]
        self.assertEqual(aliado_morre, "Seu aliado Malphite morreu para o campeão inimigo Kai'Sa.")
        self.assertEqual(inimigo_morre, "Seu aliado Malphite pegou a kill no campeão inimigo Kai'Sa.")

    def test_kill_do_jogador_nomeia_o_campeao_inimigo(self):
        texto = self.p._interpretar({"EventName": "ChampionKill", "VictimName": "Inimigo",
                                     "KillerName": "Bruno", "Assisters": []})[0]
        self.assertIn("VOCÊ pegou a kill no campeão inimigo Kai'Sa", texto)

    def test_lados_contraditorios_nao_sao_narrados(self):
        texto, importancia, _ = self.p._interpretar({"EventName": "ChampionKill", "VictimName": "Aliado",
                                                     "KillerName": "Bruno", "Assisters": []})
        self.assertEqual(importancia, 0)
        self.assertIn("não narre", texto)

    def test_segundo_item_igual_e_detectado(self):
        bastao = {"itemID": 1058, "displayName": "Bastão Desnecessariamente Grande", "price": 1250,
                  "count": 1, "consumable": False}

        def foto(itens, ouro, tempo):
            eu = jogador("Bruno", "Veigar", "ORDER", itens)
            return {"activePlayer": {"riotIdGameName": "Bruno", "currentGold": ouro, "level": 8,
                                      "championStats": {"currentHealth": 1000, "maxHealth": 1000}},
                    "allPlayers": [eu, self.aliado, self.inimigo], "events": {"Events": []},
                    "gameData": {"gameTime": tempo}}

        p = Partida()
        p._auditar = lambda _registro: None
        with patch("partida.buscar", side_effect=[foto([bastao], 1300, 500), foto([bastao, bastao], 50, 501)]):
            p.atualizar()
            novos = p.atualizar()
        self.assertTrue(any("Bastão Desnecessariamente Grande" in texto for _imp, texto, _emo in novos))
        self.assertIn(("1058", 2), p.estado_compra()["itens"])


if __name__ == "__main__":
    unittest.main()
