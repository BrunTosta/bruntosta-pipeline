"""22/12: nunca dois painéis na mesma porta; abrir de novo troca o velho pelo novo; sites não conseguem fechar o painel."""
import os, subprocess, sys, threading, time, unittest
from pathlib import Path
import requests
RAIZ = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(RAIZ)); os.environ["PAINEL_PORTA"] = "8791"
import painel_live as pl
BASE = "http://127.0.0.1:8791"
FALSO = """import sys,os; sys.path.insert(0,{r!r}); os.environ['PAINEL_PORTA']='8791'
import painel_live as p; p.VERSAO={v!r}; s=p.abrir_servidor(); print('ABRIU' if s else 'NAO',flush=True); s and s.serve_forever()"""


class T(unittest.TestCase):
    def abre(self, v): return subprocess.Popen([sys.executable, "-c", FALSO.format(r=str(RAIZ), v=v)], stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    def espera(self, v):
        for _ in range(60):
            try:
                if requests.get(BASE + "/api/versao", timeout=1).json()["versao"] == v: return True
            except (requests.RequestException, ValueError): pass
            time.sleep(0.25)
        return False
    def test_ciclo(self):
        a = self.abre("1"); b = c = None
        try:
            self.assertTrue(self.espera("1"))
            with self.assertRaises(OSError): pl.Servidor(("127.0.0.1", 8791), pl.H)          # porta exclusiva
            c = self.abre("1"); self.assertIn("NAO", c.communicate(timeout=25)[0]); self.assertIsNone(a.poll())   # igual: não abre 2.º
            self.assertEqual(requests.post(BASE + "/api/sair", timeout=3).status_code, 404); self.assertIsNone(a.poll())
            b = self.abre("2"); self.assertTrue(self.espera("2")); self.assertEqual(a.wait(10), 0)       # novo assume, velho sai
        finally:
            for p in (a, b, c):
                if p and p.poll() is None: p.kill()
    def test_pagina_se_atualiza(self):
        self.assertIn("window.PAINEL=1", pl.PAINEL); self.assertIn("location.reload()", pl.OVERLAY_CHAT); self.assertNotIn("window.PAINEL=1", pl.OVERLAY_CHAT)


if __name__ == "__main__": unittest.main()
