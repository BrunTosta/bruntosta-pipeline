"""coach_vigia.py — fica escondido desde que o Windows liga e abre o coach (09/11: coach_live.py no modo conversa)
sozinho quando uma partida de LoL começa (a API ao vivo, porta 2999, só existe dentro da partida).

Ligar no arranque do Windows:   .venv\\Scripts\\python.exe coach_vigia.py --instalar
Desligar:                       .venv\\Scripts\\python.exe coach_vigia.py --desinstalar
O que aconteceu fica em trabalho\\coach_lol\\vigia.log e coach_AAAAMMDD_HHMMSS.log.
"""
import os, socket, subprocess, sys, time
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PYTHON = AQUI / ".venv" / "Scripts" / "python.exe"
PYTHONW = AQUI / ".venv" / "Scripts" / "pythonw.exe"
# 09/11 (Bruno: "troca o vigia"): abre o Rito em modo conversa + build pelo Claude.
# Para voltar ao coach antigo: trocar para "coach_lol.py" e MODO_PAPO = False.
COACH = AQUI / "coach_live.py"
MODO_PAPO = True
LOGS = AQUI / "trabalho" / "coach_lol"
ATALHO = Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs/Startup/Coach LoL (vigia).lnk"
PORTA_TRAVA = 47999  # só um vigia de cada vez
# 18/11 (Bruno: "quando eu fechar, ele aceitar que eu fechei"): o coach grava este arquivo quando ele fecha a janela,
# fala "Rita, desliga" ou usa o atalho Desligar. Aí o vigia não reabre até a partida acabar.
FECHADO = LOGS / "fechado_pelo_jogador.txt"
EM_JOGO = {"ChampSelect", "GameStart", "InProgress", "Reconnect"}

sys.path.insert(0, str(AQUI))
from selecao import Selecao  # noqa: E402

_selecao = Selecao()


def log(msg: str):
    LOGS.mkdir(parents=True, exist_ok=True)
    with open(LOGS / "vigia.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")


def partida_ativa() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", 2999), timeout=1):
            return True
    except OSError:
        return False


def selecao_ativa() -> bool:
    return _selecao.fase() == "ChampSelect"


def coach_ja_aberto() -> bool:
    """Coach aberto à mão (Iniciar coach.bat): janela "Rito Gomes" ou a trava do coach na porta 47998."""
    try:
        import ctypes
        if ctypes.windll.user32.FindWindowW(None, "Rito Gomes"):
            return True
    except Exception:
        pass
    s = socket.socket()
    try:
        s.bind(("127.0.0.1", 47998))
        return False
    except OSError:
        return True
    finally:
        s.close()


def abrir_coach():
    LOGS.mkdir(parents=True, exist_ok=True)
    saida = open(LOGS / f"coach_{datetime.now():%Y%m%d_%H%M%S}.log", "w", encoding="utf-8")
    env = dict(
        os.environ,
        COACH_LIVE_PAPO="1" if MODO_PAPO else "0",
        COACH_LIVE_DISCRETO="1",
        COACH_LIVE_TELEPROMPTER_VOZ="0",   # 19/11: a Rita lia "Ideia de fala: ..." no ar; o teleprompter já mostra isso
        COACH_LIVE_VOZ="Kore",
        COACH_LIVE_SELECAO="1",
        COACH_LIVE_SEMPRE="1",
        # 16/11 (Bruno: "já bota o narrador pra rodar"): dupla narrador (Fenrir) + comentarista Rito (Achird).
        # Para voltar ao Rito sozinho: COACH_LIVE_DUPLA="0".
        COACH_LIVE_ABERTO=os.environ.get("COACH_LIVE_ABERTO", "1"),   # 19/11: teste do modo aberto ("0" volta ao guiado)
        # 18/12: Rita é a única IA do canal por padrão; visão de lances ligada e gancho 120 s.
        COACH_LIVE_TRIO=os.environ.get("COACH_LIVE_TRIO", "0"),
        COACH_LIVE_LANCES_TELA=os.environ.get("COACH_LIVE_LANCES_TELA", "1"),
        COACH_LIVE_GANCHO=os.environ.get("COACH_LIVE_GANCHO", "120"),
        COACH_LIVE_DUPLA="0",
        COACH_LIVE_VOZ_NARRADOR="Orus",
        PYTHONIOENCODING="utf-8",
    )
    return subprocess.Popen(
        [str(PYTHON), "-u", str(COACH)], cwd=str(AQUI), stdout=saida, stderr=subprocess.STDOUT, env=env,
        creationflags=subprocess.CREATE_NO_WINDOW,  # nenhuma janela por cima do jogo
    )


def instalar():
    ps = (f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{ATALHO}');"
          f"$s.TargetPath='{PYTHONW}';$s.Arguments='\"{Path(__file__).resolve()}\"';"
          f"$s.WorkingDirectory='{AQUI}';$s.Save()")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
    print(f"Instalado: {ATALHO}\nA partir do próximo arranque do Windows o vigia liga sozinho.")
    # liga já pelo Explorer: assim herda as chaves (setx) mais recentes, como no arranque do Windows
    subprocess.Popen(["explorer.exe", str(ATALHO)])
    print("E já foi ligado agora.")


def main():
    trava = socket.socket()
    try:
        trava.bind(("127.0.0.1", PORTA_TRAVA))
    except OSError:
        return  # já há um vigia a correr
    log("vigia ligado")
    if FECHADO.exists() and time.time() - FECHADO.stat().st_mtime > 3 * 3600:
        FECHADO.unlink(missing_ok=True)       # aviso velho (de antes de reiniciar o PC)
    coach = None
    fora_desde = None
    while True:
        if coach and coach.poll() is not None:
            log(f"coach fechou (código {coach.returncode})" + (" pelo Bruno" if FECHADO.exists() else ""))
            coach = None
            time.sleep(20)  # não reabre na tela de fim de partida
        if FECHADO.exists():
            # fechado de propósito: espera a partida (ou a seleção) acabar de verdade, por 30 s seguidos
            try:
                fase = _selecao.fase()
            except Exception:
                fase = None
            if fase in EM_JOGO or partida_ativa():
                fora_desde = None
            else:
                fora_desde = fora_desde or time.time()
                if time.time() - fora_desde > 30:
                    FECHADO.unlink(missing_ok=True)
                    fora_desde = None
                    log("partida acabou depois de o Bruno fechar: na próxima eu abro de novo")
            time.sleep(5)
            continue
        fase_selecao = selecao_ativa()
        if coach is None and (fase_selecao or partida_ativa()) and not coach_ja_aberto():
            log(("seleção detectada" if fase_selecao else "partida detectada")
                + f" → abrindo {COACH.name}" + (" (modo conversa)" if MODO_PAPO else ""))
            coach = abrir_coach()
        time.sleep(5)


if __name__ == "__main__":
    if "--instalar" in sys.argv:
        instalar()
    elif "--desinstalar" in sys.argv:
        ATALHO.unlink(missing_ok=True)
        print("Removido do arranque. (Se o vigia estiver ligado agora, fecha ao reiniciar o PC.)")
    else:
        main()
