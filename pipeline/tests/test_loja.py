import unittest
from unittest.mock import patch

import loja


class LojaTests(unittest.TestCase):
    def test_componentes_duplicados_entram_no_custo_restante(self):
        itens = {
            "1058": {"name": "Bastão Desnecessariamente Grande", "gold": {"total": 1250},
                     "tags": ["SpellDamage"], "maps": {"11": True}},
            "9999": {"name": "Item Final de Teste", "gold": {"total": 3000, "purchasable": True},
                     "tags": ["SpellDamage"], "maps": {"11": True}, "from": ["1058", "1058"],
                     "stats": {"FlatMagicDamageMod": 100}, "plaintext": "muito AP"},
        }
        campeoes = {"veigar": {"tags": ["Mage"]}}
        bastoes = [{"itemID": 1058, "count": 1}, {"itemID": 1058, "count": 1}]
        with patch.object(loja, "_itens", itens), patch.object(loja, "_campeoes", campeoes):
            texto = loja.sugestoes("Veigar", bastoes, 1300, [])
        self.assertIn("Item Final de Teste", texto)
        self.assertIn("falta 500", texto)
        self.assertIn("DÁ para fechar agora", texto)


if __name__ == "__main__":
    unittest.main()
