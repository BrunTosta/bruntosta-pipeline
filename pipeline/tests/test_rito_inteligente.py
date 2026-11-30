import unittest

from rito_inteligente import (CapturaLoL, Mensagem, RitoInteligente, SaidaConsole,
                              relevante_youtube, sugestao_em_ingles, traduzir_lol)


class RitoInteligenteTests(unittest.TestCase):
    def setUp(self):
        self.saida = SaidaConsole()
        self.rito = RitoInteligente(self.saida)

    def test_traduz_sem_apagar_jargao(self):
        self.assertEqual(traduzir_lol("Play safe, jungle is bot"), "joga safe, selva is bot")

    def test_nao_repete_mensagem(self):
        msg = Mensagem("lol", "ally", "Need help")
        self.assertTrue(self.rito.receber(msg))
        self.assertFalse(self.rito.receber(msg))
        self.assertEqual(len(self.saida.falas), 1)

    def test_mensagem_privada_nao_e_falada(self):
        self.assertFalse(self.rito.receber(Mensagem("youtube", "Ana", "telefone 123", privada=True)))
        self.assertEqual(self.saida.falas, [])

    def test_sugestao_nunca_envia_chat(self):
        self.assertEqual(self.rito.pedido_de_resposta("como digo que vou jogar recuado?"), "I'll play safe.")
        self.assertIn("Você pode dizer: I'll play safe.", self.saida.falas[-1])
        self.assertIsNone(sugestao_em_ingles("qual a build?"))

    def test_captura_lol_real_permanece_bloqueada(self):
        with self.assertRaises(RuntimeError):
            CapturaLoL().iniciar()

    def test_filtro_youtube_rejeita_spam_e_prioriza_pergunta(self):
        self.assertEqual(relevante_youtube("kkkkkkkkkkkk"), 0)
        self.assertEqual(relevante_youtube("Você vai jogar de Veigar?"), 3)


if __name__ == "__main__":
    unittest.main()
