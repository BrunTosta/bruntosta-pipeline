"""Regra 10 (22/11): classes MASTER/PREVIEW/VERTICAL, revisão presa ao sha256 e aprovação que cai se o MASTER mudar.
Vídeos de teste sintéticos (ffmpeg testsrc) numa pasta temporária; nada do projeto é tocado."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import integridade  # noqa: E402


def gerar(p, w, h, cor="red"):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                    f"color=c={cor}:s={w}x{h}:r=60:d=1", "-c:v", "libx264", "-b:v", "10M", str(p)], check=True)


class Integridade(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = Path(tempfile.mkdtemp())
        cls.master = cls.d / "longo.mp4"
        cls.vert = cls.d / "short_x.mp4"
        cls.cel = cls.d / "celular_longo.mp4"
        cls.baixo = cls.d / "longo360.mp4"
        gerar(cls.master, 1920, 1080)
        gerar(cls.vert, 1080, 1920)
        gerar(cls.cel, 1920, 1080)
        gerar(cls.baixo, 640, 360)

    def test_classes(self):
        self.assertEqual(integridade.classe(self.master), "MASTER")
        self.assertEqual(integridade.classe(self.vert), "VERTICAL")
        self.assertEqual(integridade.classe(self.cel), "PREVIEW")      # pelo nome, mesmo em 1080p
        self.assertEqual(integridade.classe(self.baixo), "PREVIEW")    # pela resolução, mesmo sem prefixo

    def test_preview_nao_e_fonte(self):
        with self.assertRaises(ValueError):
            integridade.exigir_final(self.cel)
        integridade.exigir_final(self.master)

    def test_revisao_presa_ao_hash(self):
        f = integridade.ficha(self.master)
        self.assertTrue(integridade.revisao_vale({"master": f}, self.master)[0])
        self.assertFalse(integridade.revisao_vale({"video": "x"}, self.master)[0])        # antiga/copiada
        self.assertFalse(integridade.revisao_vale({"master": {**f, "sha256": "0" * 64}}, self.master)[0])
        self.assertFalse(integridade.revisao_vale({"master": {**f, "classe": "PREVIEW"}}, self.master)[0])

    def test_aprovacao_cai_se_master_mudar(self):
        m = self.d / "longo_muda.mp4"
        gerar(m, 1920, 1080, "red")
        lote_p = self.d / "lote.json"
        lote_p.write_text(json.dumps({"data": "2026-11-22", "aprovado": True,
                                      "itens": [{"ficheiro": str(m), "tipo": "longo"}]}), encoding="utf-8")
        self.assertTrue(any("sem sha256" in p for p in integridade.conferir_lote(json.loads(lote_p.read_text()))))
        integridade.selar(lote_p)
        lote = json.loads(lote_p.read_text(encoding="utf-8"))
        lote["aprovado"] = True
        lote_p.write_text(json.dumps(lote), encoding="utf-8")
        self.assertEqual(integridade.invalidar_se_mudou(lote_p)[1], [])
        gerar(m, 1920, 1080, "blue")                              # MASTER re-renderizado depois da aprovação
        lote, probs = integridade.invalidar_se_mudou(lote_p)
        self.assertTrue(probs)
        self.assertFalse(json.loads(lote_p.read_text(encoding="utf-8"))["aprovado"])
        self.assertIn("aprovacao_invalidada", lote)

    def test_lote_antigo_nao_e_tocado(self):
        self.assertEqual(integridade.conferir_lote({"data": "2026-11-21", "itens": [{"ficheiro": str(self.cel)}]}), [])


if __name__ == "__main__":
    unittest.main()
