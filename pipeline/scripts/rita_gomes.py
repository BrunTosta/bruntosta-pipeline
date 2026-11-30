"""rita_gomes.py — ligar / desligar a Rita + Gomes pelos atalhos da Área de Trabalho (18/11).

  pythonw scripts\\rita_gomes.py ligar      abre o trio escondido (só a janelinha "Rito Gomes"), igual ao vigia
  pythonw scripts\\rita_gomes.py desligar   fecha o trio e avisa o vigia para NÃO reabrir até a partida acabar
"""
import subprocess, sys, time
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
import coach_vigia as v  # noqa: E402


def processos_coach():
    ps = ("Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | "
          "Where-Object { $_.CommandLine -like '*coach_live.py*' } | ForEach-Object { $_.ProcessId }")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    return [int(x) for x in r.stdout.split() if x.strip().isdigit()]


def desligar():
    v.FECHADO.parent.mkdir(parents=True, exist_ok=True)
    v.FECHADO.write_text(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} atalho desligar", encoding="utf-8")
    for pid in processos_coach():
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    v.log("Bruno desligou pelo atalho: não reabro até a partida acabar")


def ligar():
    v.FECHADO.unlink(missing_ok=True)
    if v.coach_ja_aberto():
        return
    v.log("Bruno ligou pelo atalho")
    v.abrir_coach()


if __name__ == "__main__":
    {"ligar": ligar, "desligar": desligar}[sys.argv[1] if len(sys.argv) > 1 else "ligar"]()
