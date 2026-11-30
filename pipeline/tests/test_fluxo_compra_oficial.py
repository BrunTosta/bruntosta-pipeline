"""Teste offline de receita oficial e proteção contra mudanças de compra."""
import json
import unittest
from pathlib import Path
from coach_live import compra_mudou
from teste_consultor_local import compra_de_componentes


class FluxoCompraOficialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        arquivo = Path(__file__).resolve().parents[1] / 'recursos' / 'ddragon' / '16.23.1' / 'item.json'
        cls.itens = json.loads(arquivo.read_text(encoding='utf-8'))['data']

    def test_receita_real_com_componente_duplicado(self):
        item = self.itens['3089']
        receita = item['from']
        precos = {i: self.itens[i]['gold']['total'] for i in receita}
        calculo = compra_de_componentes(item['gold']['total'], receita, ['1058'], precos, 600)
        self.assertEqual(calculo['custo_restante'], 2300)
        self.assertEqual(calculo['falta_ouro'], 1700)
        self.assertFalse(calculo['pode_comprar'])

    def test_alteracao_na_compra_invalida_snapshot(self):
        antes = {'ouro': 2300, 'itens': (('1058', 1),)}
        depois = {'ouro': 0, 'itens': (('3089', 1),)}
        self.assertTrue(compra_mudou(antes, depois))


if __name__ == '__main__':
    unittest.main()
