import unittest
from consultor_gemini import consultar


class GeminiTests(unittest.TestCase):
    def test_compra_fica_bloqueada_mesmo_com_credencial(self):
        self.assertIn("em teste", consultar("Qual item eu compro?", "ouro 600", "chave"))

    def test_sem_partida_nao_inventa(self):
        self.assertIn("Sem dados", consultar("Como estamos?", "Fora de partida", "chave"))

    def test_falha_do_servico_nao_vira_conselho(self):
        class Models:
            def generate_content(self, **kwargs):
                raise RuntimeError("falha")
        cliente = type("Cliente", (), {"models": Models()})()
        self.assertIn("não respondeu", consultar("Como estamos?", "Veigar 0/0/0", "chave", cliente))


if __name__ == "__main__":
    unittest.main()
