"""rita_gomes.py — ligar / desligar a Rita + Gomes pelos atalhos da Área de Trabalho (18/11).

  pythonw scripts\\rita_gomes.py ligar      abre o trio escondido (só a janelinha "Rito Gomes"), igual ao vigia
  pythonw scripts\\rita_gomes.py desligar   fecha o trio e avisa o vigia para NÃO reabrir até a partida acabar
"""
import os, subprocess, sys, time
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
import coach_vigia as v  # noqa: E402


def processos_coach(script="coach_live.py"):
    ps = ("Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | "
          f"Where-Object {{ $_.CommandLine -like '*{script}*' }} | ForEach-Object {{ $_.ProcessId }}")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    return [int(x) for x in r.stdout.split() if x.strip().isdigit()]


def desligar():
    v.FECHADO.parent.mkdir(parents=True, exist_ok=True)
    v.FECHADO.write_text(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} atalho desligar", encoding="utf-8")
    for pid in processos_coach() + processos_coach("provocador.py"):
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    v.log("Bruno desligou pelo atalho: não reabro até a partida acabar")


def abrir_provocador():
    """04/12: perguntas da Rita só no fone (provocador.py). set PROVOCADOR=0 desliga."""
    if os.environ.get("PROVOCADOR") == "0" or processos_coach("provocador.py"):
        return
    saida = open(v.LOGS / f"provocador_{time.strftime('%Y%m%d_%H%M%S')}.log", "w", encoding="utf-8")
    # pythonw: outro .exe, a captura do OBS (por python.exe) nunca confunde com a janela da Rita
    subprocess.Popen([str(v.PYTHONW), "-u", str(AQUI / "provocador.py")], cwd=str(AQUI), stdout=saida,
                     stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                     creationflags=subprocess.CREATE_NO_WINDOW)


def ligar():
    v.FECHADO.unlink(missing_ok=True)
    abrir_provocador()
    if v.coach_ja_aberto():
        return
    v.log("Bruno ligou pelo atalho")
    v.abrir_coach()


if __name__ == "__main__":
    {"ligar": ligar, "desligar": desligar}[sys.argv[1] if len(sys.argv) > 1 else "ligar"]()
