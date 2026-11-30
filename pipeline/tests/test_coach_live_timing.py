import tempfile
import unittest
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import coach_live
from coach_live import (carregar_assunto, carregar_pauta_voz, compra_mudou, janela_segura,
                        pode_retomar_assunto, salvar_assunto)


class CoachTimingTests(unittest.TestCase):
    def test_continuidade_sem_confundir_pessoa_mencionada_com_destinatario(self):
        self.assertEqual(coach_live.destinatario_conversa("Como está a relação entre você e a Rita?", "gomes", 20), "gomes")
        self.assertEqual(coach_live.destinatario_conversa("Rita, como está sua relação com o Gomes?", "gomes", 10), "rita")
        self.assertEqual(coach_live.destinatario_conversa("Rita, o que você e a Rita diriam?", "gomes", 10), "rita")
        self.assertEqual(coach_live.destinatario_conversa("Como está a relação entre você e a Rita?", "gomes", 31), "rita")

    def test_silence_nao_e_fala(self):
        self.assertFalse(coach_live.tem_palavra("silence"))
        self.assertTrue(coach_live.tem_palavra("O silêncio da partida é estranho"))
    def partida(self, *, morto=False, base_ate=0):
        return SimpleNamespace(dados={"ok": True}, eu={"isDead": morto}, base_ate=base_ate)

    def test_combate_bloqueia_qualquer_fala(self):
        self.assertEqual(janela_segura(self.partida(morto=True), 100, 105), "")

    def test_morto_e_base_sao_janelas_seguras(self):
        self.assertEqual(janela_segura(self.partida(morto=True), 100, 99), "morto")
        self.assertEqual(janela_segura(self.partida(base_ate=120), 100, 99), "base")

    def test_pauta_ignora_cabecalho_e_comentario(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "pauta.txt"
            p.write_text("TEMA: teste\nCAMPEAO: Veigar\n# nota\n- Primeiro item e por quê\n", encoding="utf-8")
            self.assertEqual(carregar_pauta_voz(p), ["Primeiro item e por quê"])

    def test_conselho_so_invalida_quando_compra_muda(self):
        base = {"ouro": 500, "itens": (("1056", 1),)}
        self.assertFalse(compra_mudou(base, {"ouro": 524, "itens": (("1056", 1),)}))
        self.assertTrue(compra_mudou(base, {"ouro": 50, "itens": (("1056", 1), ("1058", 1))}))

    def test_assunto_so_retorna_em_janela_segura(self):
        assunto = {"titulo": "240p"}
        self.assertTrue(pode_retomar_assunto(assunto, "calma", 200, 100, 180, 170))
        self.assertFalse(pode_retomar_assunto(assunto, "", 200, 100, 180, 170))
        self.assertFalse(pode_retomar_assunto(assunto, "calma", 150, 100, 120, 110))
        self.assertFalse(pode_retomar_assunto(assunto, "calma", 200, 100, 197, 170))

    def test_assunto_persiste_e_pode_ser_encerrado(self):
        with tempfile.TemporaryDirectory() as d:
            arquivo = Path(d) / "assuntos.json"
            with patch("coach_live.ASSUNTOS", arquivo):
                salvo = salvar_assunto({"titulo": "Vídeo em 240p", "resumo": "Problema resolvido",
                                         "proxima_pergunta": "O que você mudou?"})
                self.assertEqual(salvo["titulo"], "Vídeo em 240p")
                self.assertEqual(carregar_assunto()["proxima_pergunta"], "O que você mudou?")
                salvar_assunto(None, "Agora grava em boa qualidade")
                dados = json.loads(arquivo.read_text(encoding="utf-8"))
                self.assertIsNone(dados["ativo"])
                self.assertEqual(dados["historico"][-1]["titulo"], "Vídeo em 240p")

    def test_chamadas_naturais_estao_no_prompt(self):
        prompt = " ".join(coach_live.PAPO_FATOS.split())
        self.assertIn("fala, parça", prompt)
        self.assertIn("e aí, doido", prompt)
        nomes = {f.name for f in coach_live.FERRAMENTAS_PAPO[0].function_declarations}
        self.assertIn("guardar_assunto", nomes)
        self.assertIn("encerrar_assunto", nomes)


if __name__ == "__main__":
    unittest.main()
