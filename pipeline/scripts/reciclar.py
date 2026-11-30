"""Manda ficheiros para a Reciclagem do Windows (recuperáveis até o Bruno a esvaziar).

Uso: .venv\\Scripts\\python.exe scripts\\reciclar.py "<ficheiro>" ["<ficheiro>" ...]
Só para ficheiros aprovados pelo Bruno (lista "Gravações para apagar" de um lote aprovado, ou pedido direto).
Regista cada ficheiro em config\\apagados.csv.
"""
import csv
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent
REGISTO = PASTA / "config" / "apagados.csv"


def para_reciclagem(caminho):
    """Usa a API do Windows (via VisualBasic) que envia para a Reciclagem em vez de apagar de vez."""
    caminho = Path(caminho).resolve()
    if not caminho.exists():
        return False, "não existe"
    tamanho = caminho.stat().st_size
    comando = ("Add-Type -AssemblyName Microsoft.VisualBasic; "
               "[Microsoft.VisualBasic.FileIO.FileSystem]::{0}($env:ALVO, 'OnlyErrorDialogs', 'SendToRecycleBin')"
               .format("DeleteDirectory" if caminho.is_dir() else "DeleteFile"))
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", comando],
                       env={**__import__("os").environ, "ALVO": str(caminho)}, capture_output=True, text=True)
    if r.returncode != 0 or caminho.exists():
        return False, r.stderr.strip()[-300:] or "falhou"
    novo = not REGISTO.exists()
    with REGISTO.open("a", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        if novo:
            w.writerow(["data", "ficheiro", "gb"])
        w.writerow([datetime.now().strftime("%Y-%m-%d %H:%M"), str(caminho), f"{tamanho / 1024**3:.2f}"])
    return True, f"{tamanho / 1024**3:.2f} GB"


if __name__ == "__main__":
    for alvo in sys.argv[1:]:
        ok, info = para_reciclagem(alvo)
        print(f"{'Reciclagem' if ok else 'FALHOU'}: {alvo} ({info})")
