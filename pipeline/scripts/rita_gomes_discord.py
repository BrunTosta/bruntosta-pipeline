"""rita_gomes_discord.py — atalho SEPARADO: Rita + Gomes numa call privada do Discord (05/12, teste isolado, caminho A).

  pythonw scripts\\rita_gomes_discord.py ligar      fecha o coach normal (se aberto), liga o bot e abre o coach no modo Discord
  pythonw scripts\\rita_gomes_discord.py desligar   fecha o coach e o bot
  python  scripts\\rita_gomes_discord.py teste      só o bot: entra no canal, toca 3 bipes e sai

O modo Discord só existe dentro deste atalho (variáveis de ambiente do processo). O atalho normal "Rita + Gomes - ligar"
não muda nada. Desligado: só o microfone do headset entra; a voz sai pelo bot; cada um fala só quando é chamado pelo
nome; sem chat da live, sem espectadores, sem provocador, sem guia, sem conversa automática, sem dados da partida.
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
import rita_gomes as rg  # noqa: E402

PY_DISCORD = AQUI / "recursos" / "discord-venv" / "Scripts" / "python.exe"
PYW_DISCORD = AQUI / "recursos" / "discord-venv" / "Scripts" / "pythonw.exe"
PONTE = AQUI / "discord_ponte.py"

MODO_DISCORD = {
    "COACH_SAIDA_DISCORD": "1",
    "COACH_LIVE_SO_NOME": "1",
    "COACH_MIC_DISCORD": "1",          # 05/12: ela ouve a call do Discord (não o microfone do PC)
    "COACH_LIVE_GOMES_IGUAL": "0",       # fala sem nome não vai para ninguém
    "COACH_LIVE_YOUTUBE": "0",
    "COACH_LIVE_ESPECTADORES": "0",
    "COACH_LIVE_GUIA": "0",
    "COACH_LIVE_FICHA_AO_FALAR": "0",
    "PROVOCADOR": "0",
}


def desligar():
    rg.desligar()
    # 05/12: primeiro pede para os bots SAÍREM da call (b"Q"); matar à força deixou a call do servidor quebrada e a
    # conta do Bruno caía em toda call daquele servidor. Só mata quem não saiu em 8 s.
    import socket
    if rg.processos_coach("discord_ponte.py"):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        for porta in (47998, 47997):
            s.sendto(b"Q", ("127.0.0.1", porta))
        fim = time.time() + 8
        while time.time() < fim and rg.processos_coach("discord_ponte.py"):
            time.sleep(0.5)
    for pid in rg.processos_coach("discord_ponte.py"):
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    v.log("Discord: Bruno desligou o modo Discord")


def ligar():
    desligar()                       # nunca duas instâncias disputando o microfone
    time.sleep(2)
    v.FECHADO.unlink(missing_ok=True)
    saida = open(v.LOGS / f"discord_ponte_{time.strftime('%Y%m%d_%H%M%S')}.log", "w", encoding="utf-8")
    subprocess.Popen([str(PYW_DISCORD), "-u", str(PONTE), "ponte"], cwd=str(AQUI), stdout=saida,
                     stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                     creationflags=subprocess.CREATE_NO_WINDOW)
    if (Path.home() / ".bruntosta" / "discord_gomes.json").exists():   # 05/12: o Gomes fala pelo bot dele
        saida_g = open(v.LOGS / f"discord_ponte_gomes_{time.strftime('%Y%m%d_%H%M%S')}.log", "w", encoding="utf-8")
        subprocess.Popen([str(PYW_DISCORD), "-u", str(PONTE), "boca"], cwd=str(AQUI), stdout=saida_g,
                         stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONIOENCODING="utf-8", DISCORD_VOZ="gomes"),
                         creationflags=subprocess.CREATE_NO_WINDOW)
    os.environ.update(MODO_DISCORD)  # só neste processo e no coach que ele abre
    v.log("Discord: Bruno ligou o modo Discord")
    v.abrir_coach()


def teste():
    subprocess.run([str(PY_DISCORD), "-u", str(PONTE), "teste"], cwd=str(AQUI))


if __name__ == "__main__":
    {"ligar": ligar, "desligar": desligar, "teste": teste}[sys.argv[1] if len(sys.argv) > 1 else "ligar"]()
