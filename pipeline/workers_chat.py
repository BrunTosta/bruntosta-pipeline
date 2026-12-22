"""Workers do chat (22/12): um processo por rede lê o chat e publica no barramento local (barramento_chat.py).

  python workers_chat.py            supervisor: abre YouTube, Twitch, Kick e TikTok e reabre o que cair
  python workers_chat.py --estado   mostra quem está vivo, as últimas mensagens e a cota gasta hoje

Isolamento: se um cair, os outros seguem. As chaves do ambiente (Gemini, Riot...) são retiradas de todos os workers.
As quatro redes são lidas como espectador, sem login. O config/token.json só é aberto pelo worker do YouTube, e só quando
a reserva (API oficial) entra.
Fecha sozinho depois de 10 min sem ninguém lendo o barramento (não gasta cota à toa)."""
import os, re, socket, subprocess, sys, threading, time
from pathlib import Path
from barramento_chat import AQUI, BANCO, Barramento, CotaYouTube

REDES = ("youtube", "twitch", "kick", "tiktok")
PORTA_TRAVA = 47995
SEM_LEITOR_S = 600


def ambiente_limpo(env=None):
    return {k: v for k, v in (env or os.environ).items() if not re.search(r"KEY|TOKEN|SECRET|PASS|SENHA|CREDENTIAL", k, re.I)}


def publicador(b, rede):
    def receber(msgs):
        for m in msgs:
            b.publicar(rede, "mensagem", {**m, "origem": m.get("origem") or rede}, chave=f"{rede}:{m['id']}")

    def status(s):
        print(f"[{rede}] {s}", flush=True); b.publicar(rede, "status", {"texto": s})
    return receber, status


def worker(rede):
    b = Barramento(); receber, status = publicador(b, rede)
    threading.Thread(target=lambda: (sys.stdin.read(), os._exit(0)), daemon=True).start()   # supervisor morreu: sai junto
    leitor = None
    if rede == "youtube":
        from chat_youtube import ChatYouTube
        ChatYouTube(receber, status, cota=CotaYouTube(b)).iniciar()
    elif rede == "tiktok":
        from chat_tiktok import ChatTikTok
        leitor = ChatTikTok(receber, lambda n: b.publicar("tiktok", "entrou", {"nome": n}), status); leitor.iniciar()
    else:
        from chat_twitch_kick import ChatTwitchKick
        ChatTwitchKick(receber, status).iniciar(so=rede)
    while True:
        b.sinal(rede, espectadores=getattr(leitor, "espectadores", None)); time.sleep(5)


def supervisor():
    trava = socket.socket()
    try:
        trava.bind(("127.0.0.1", PORTA_TRAVA))      # só um supervisor por vez (a porta não aceita conexão)
    except OSError:
        print("workers já estão abertos."); return
    b = Barramento(); b.limpar(); inicio = time.time(); ps = {}
    print(f"== workers do chat {time.strftime('%d/%m %H:%M:%S')}", flush=True)
    est = {r: dict(quedas=0, volta=0.0, desde=0.0) for r in REDES}
    try:
        while True:
            agora = time.time()
            for r in REDES:
                p, e = ps.get(r), est[r]
                if p and p.poll() is None:
                    if agora - e["desde"] > 60 and b.ver_sinal(r, 60) is None:
                        print(f"[{r}] travado, reabrindo", flush=True); p.kill()
                    elif agora - e["desde"] > 300:
                        e["quedas"] = 0
                    continue
                if p:
                    e["quedas"] += 1; e["volta"] = agora + min(60, 2 ** e["quedas"]); ps[r] = None
                    print(f"[{r}] caiu (código {p.returncode}); volta em {e['volta']-agora:.0f} s", flush=True)
                elif agora >= e["volta"]:
                    ps[r] = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--rede", r], cwd=str(AQUI), stdin=subprocess.PIPE,
                                             env={**ambiente_limpo(), "PYTHONIOENCODING": "utf-8"},
                                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    e["desde"] = agora
            b.sinal("supervisor", vivos=[r for r in REDES if ps.get(r)])
            if agora - max(inicio, b.ultimo_leitor()) > SEM_LEITOR_S:
                print("ninguém lendo há 10 min, fechando.", flush=True); return
            time.sleep(2)
    finally:
        for p in ps.values():
            if p and p.poll() is None:
                p.kill()


def estado():
    b = Barramento(); s = b.ver_sinal("supervisor")
    print("supervisor:", "aberto" if s else "fechado")
    for r in REDES:
        st = b._x("SELECT dados FROM eventos WHERE rede=? AND tipo='status' ORDER BY n DESC LIMIT 1", (r,))
        n = b._x("SELECT COUNT(*) FROM eventos WHERE rede=? AND tipo='mensagem' AND t>?", (r, time.time() - 3600))[0][0]
        print(f"  {r:8} {'vivo' if s and b.ver_sinal(r) is not None else 'parado'} | {n} mensagens na última hora | {st[0][0] if st else '-'}")
    c = CotaYouTube(b); print(f"cota do YouTube gasta pela reserva hoje: {c.usado()} de {c.teto}; renova em {c.renova_em()/3600:.1f} h")


if __name__ == "__main__":
    for f in (sys.stdout, sys.stderr):
        try: f.reconfigure(encoding="utf-8", errors="replace")
        except Exception: pass
    if "--rede" in sys.argv: worker(sys.argv[sys.argv.index("--rede") + 1])
    elif "--estado" in sys.argv: estado()
    else: supervisor()
