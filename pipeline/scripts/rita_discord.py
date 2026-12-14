"""rita_discord.py — "Rita sozinha no Discord" (06/12).

  pythonw scripts\\rita_discord.py ligar      liga o bot da Rita (segue o Bruno) e o coach no modo Discord, SEM janela
  pythonw scripts\\rita_discord.py desligar   a Rita sai da call limpo e o coach fecha

Como funciona:
- O bot da Rita entra na call em que o Bruno estiver, só nos servidores liberados (lista "servidores" do
  ~/.bruntosta/discord.json; sem lista = só o servidor BrunTosta). Troca de sala junto e sai quando ele sai.
- Ela ouve a call, mas só responde quando alguém diz "Rita" (reconhecedor no PC, placa de vídeo). Sabe quem chamou.
- Mesma Rita do atalho "Iniciar Rita sozinha": prompt enxuto, amiga que aprende, editora, lances vistos pelo OBS,
  trava de limite. Sem Gomes. Sem janela: o Discord é a "tela" dela.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "scripts"))
import coach_vigia as v  # noqa: E402
import rita_gomes_discord as rgd  # noqa: E402

MODO = {
    "COACH_LIVE_TRIO": "0",            # só a Rita
    "COACH_SAIDA_DISCORD": "1",        # a voz sai pelo bot
    "COACH_MIC_DISCORD": "1",          # o ouvido é a call
    "COACH_LIVE_PELO_NOME": "1",       # só responde quando chamam "Rita"
    "COACH_LIVE_CHAT": "0",            # leitor do chat do LoL desligado
    "COACH_LIVE_LANCES_TELA": "1",     # vê os lances pelo OBS
    "COACH_LIVE_JANELA": "0",          # sem a janela "Rito Gomes" na barra de tarefas
    "PROVOCADOR": "0",
}


def desligar():
    rgd.desligar()


def ligar():
    desligar()                         # nunca duas instâncias
    time.sleep(2)
    v.FECHADO.unlink(missing_ok=True)
    saida = open(v.LOGS / f"discord_ponte_{time.strftime('%Y%m%d_%H%M%S')}.log", "w", encoding="utf-8")
    subprocess.Popen([str(rgd.PYW_DISCORD), "-u", str(rgd.PONTE), "ponte"], cwd=str(AQUI), stdout=saida,
                     stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONIOENCODING="utf-8", DISCORD_SEGUIR="1"),
                     creationflags=subprocess.CREATE_NO_WINDOW)
    os.environ.update(MODO)
    v.log("Discord: Bruno ligou a Rita sozinha no Discord")
    v.abrir_coach()


if __name__ == "__main__":
    {"ligar": ligar, "desligar": desligar}[sys.argv[1] if len(sys.argv) > 1 else "ligar"]()
