"""descartar_ultima_partida.py — manda a ÚLTIMA gravação para a Lixeira (02/12, pedido do Bruno).

Atalho na área de trabalho: "Descartar última partida".
- Pega a gravação horizontal mais recente em entrada/ e a vertical da mesma partida em entrada/Entrada-Vertical
  (a que começou até 2 min antes ou depois).
- Mostra os arquivos (nome, tamanho, duração aproximada) e PERGUNTA antes. Nada é apagado de vez: vai para a Lixeira.
- Se o OBS ainda estiver gravando o arquivo (preso), não mexe e avisa.
- Registro em trabalho/descartes.log.

Teste sem apagar nada: .venv\\Scripts\\python.exe -X utf8 scripts\\descartar_ultima_partida.py --simular
"""
import ctypes
import os
import re
import sys
import time
from ctypes import wintypes
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
HORIZONTAL = RAIZ / "entrada"
VERTICAL = RAIZ / "entrada" / "Entrada-Vertical"
LOG = RAIZ / "trabalho" / "descartes.log"
EXT = {".mp4", ".mkv", ".mov", ".flv"}
NOME = re.compile(r"(\d{4}-\d{2}-\d{2} \d{2}-\d{2}-\d{2})")
JANELA_S = 120          # vertical e horizontal começam juntas; tolera 2 min de diferença


def inicio(p: Path):
    m = NOME.search(p.stem)
    if m:
        try:
            return datetime.strptime(m.group(1), "%Y-%m-%d %H-%M-%S").timestamp()
        except ValueError:
            pass
    return p.stat().st_ctime


def gravacoes(pasta: Path):
    if not pasta.is_dir():
        return []
    return sorted((p for p in pasta.iterdir() if p.is_file() and p.suffix.lower() in EXT),
                  key=lambda p: p.stat().st_mtime, reverse=True)


def em_uso(p: Path) -> bool:
    """O OBS segura o arquivo enquanto grava: renomear para o mesmo nome falha."""
    try:
        os.replace(p, p)
        return False
    except OSError:
        return True


def lixeira(p: Path) -> bool:
    """SHFileOperation com FOF_ALLOWUNDO = vai para a Lixeira do Windows (recuperável)."""
    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR),
                    ("pTo", wintypes.LPCWSTR), ("fFlags", ctypes.c_uint16), ("fAnyOperationsAborted", wintypes.BOOL),
                    ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]
    FO_DELETE, FOF_ALLOWUNDO, FOF_NOCONFIRMATION, FOF_SILENT = 3, 0x40, 0x10, 0x4
    op = SHFILEOPSTRUCTW(None, FO_DELETE, str(p) + "\0", None,
                         FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT, False, None, None)
    return ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op)) == 0 and not p.exists()


def descricao(p: Path) -> str:
    st = p.stat()
    dur = max(0, st.st_mtime - inicio(p))
    return f"{p.name}  ({st.st_size / 1e9:.2f} GB, ~{int(dur // 60)} min)"


def registrar(txt):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {txt}\n")


def main(simular=False):
    try:
        import tkinter as tk
        from tkinter import messagebox
        raiz = tk.Tk()
        raiz.withdraw()
        raiz.attributes("-topmost", True)
        aviso = lambda t, m: messagebox.showinfo(t, m, parent=raiz)                    # noqa: E731
        pergunta = lambda t, m: messagebox.askyesno(t, m, icon="warning", default="no", parent=raiz)  # noqa: E731
    except Exception:
        aviso = lambda t, m: print(f"[{t}] {m}")                                         # noqa: E731
        pergunta = lambda t, m: (print(f"[{t}] {m}"), False)[1]                         # noqa: E731

    hs = gravacoes(HORIZONTAL)
    if not hs:
        aviso("Descartar última partida", f"Nenhuma gravação encontrada em:\n{HORIZONTAL}")
        return
    h = hs[0]
    alvos = [h]
    for v in gravacoes(VERTICAL):
        if abs(inicio(v) - inicio(h)) <= JANELA_S:
            alvos.append(v)
            break

    presos = [p for p in alvos if em_uso(p)]
    if presos:
        aviso("Descartar última partida", "O OBS ainda está gravando:\n\n" + "\n".join(p.name for p in presos)
              + "\n\nPare a gravação primeiro e clique de novo.")
        return

    lista = "\n".join(("• " + descricao(p) + ("   [vertical]" if p.parent == VERTICAL else "")) for p in alvos)
    if len(alvos) == 1:
        lista += "\n\n(não achei a gravação vertical desta partida)"
    horas = (time.time() - h.stat().st_mtime) / 3600
    if horas > 6:   # proteção: a "última" pode ser de outro dia se a partida de agora não foi gravada
        lista += f"\n\n⚠ ATENÇÃO: essa gravação terminou há {horas:.0f} h. Confira se é mesmo a partida que você quer jogar fora."
    if simular:
        print("SIMULAÇÃO — iria para a Lixeira:\n" + lista)
        return
    if not pergunta("Descartar última partida",
                    "Mandar para a Lixeira a última partida?\n\n" + lista
                    + "\n\nDá para recuperar pela Lixeira se mudar de ideia."):
        return
    ok, falha = [], []
    for p in alvos:
        (ok if lixeira(p) else falha).append(p.name)
    registrar(f"Lixeira: {ok} | falhou: {falha}")
    aviso("Descartar última partida",
          ("Foi para a Lixeira:\n" + "\n".join(ok) if ok else "") +
          (("\n\nNão consegui mover:\n" + "\n".join(falha)) if falha else ""))


if __name__ == "__main__":
    main(simular="--simular" in sys.argv)
