import unittest
from teste_consultor_local import compra_de_componentes, pode_comprar, resposta_segura


class ConsultorLocalTests(unittest.TestCase):
    def test_compra_exige_ouro_suficiente(self):
        self.assertFalse(pode_comprar(600, 1250))
        self.assertTrue(pode_comprar(1250, 1250))
        self.assertIn("650", resposta_segura(600, 1250))

    def test_dados_ausentes_ou_invalidos_nao_autorizam_compra(self):
        self.assertIsNone(pode_comprar(None, 1250))
        self.assertIsNone(pode_comprar(100, -1))
        self.assertIn("Não consigo confirmar", resposta_segura(None, 1250))

    def test_componentes_duplicados_e_dados_ausentes(self):
        resultado = compra_de_componentes(3000, ["a", "a"], ["a"], {"a": 1250}, 600)
        self.assertEqual(resultado, {"custo_restante": 1750, "pode_comprar": False, "falta_ouro": 1150})
        self.assertIsNone(compra_de_componentes(3000, ["a"], ["a"], {}, 600))


if __name__ == "__main__":
    unittest.main()
