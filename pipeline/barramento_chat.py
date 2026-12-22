"""Barramento local do chat da live (22/12). Os workers (workers_chat.py) publicam; Rita e painel só leem daqui.

Fica num SQLite em trabalho/barramento/chat.db: não abre porta de rede, aguenta vários leitores e nada se perde quando
a Rita reabre (cada leitor guarda onde parou). Quem consome NÃO precisa de chave nem fala com YouTube/Twitch/TikTok.

    c = ClienteChat("rita", ao_receber=f, ao_entrar=g, ao_status=h); c.iniciar()
    ao_receber recebe [{"id","autor","texto","t","super","tipo","membro_novo","moderador","origem"}]

Cota do YouTube (10.000 unidades por dia, dividida com a publicação de vídeos): ver CotaYouTube."""
import json, os, sqlite3, subprocess, sys, threading, time
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BANCO = Path(os.environ.get("COACH_CHAT_PASTA") or AQUI / "trabalho" / "barramento") / "chat.db"   # a variável é para teste
GUARDA_H = 48            # horas que uma mensagem fica no barramento
VIVO_S = 20              # sem sinal do supervisor por mais que isso = workers fechados


class Barramento:
    def __init__(self, banco=None):
        self.banco = Path(banco or BANCO)
        self.banco.parent.mkdir(parents=True, exist_ok=True)
        self.trava = threading.RLock()
        self.con = sqlite3.connect(str(self.banco), timeout=10, check_same_thread=False, isolation_level=None)
        self.con.execute("PRAGMA journal_mode=WAL"); self.con.execute("PRAGMA synchronous=NORMAL")
        for s in ("CREATE TABLE IF NOT EXISTS eventos(n INTEGER PRIMARY KEY AUTOINCREMENT, t REAL, rede TEXT, tipo TEXT, chave TEXT UNIQUE, dados TEXT)",
                  "CREATE TABLE IF NOT EXISTS leitores(nome TEXT PRIMARY KEY, n INTEGER, t REAL)",
                  "CREATE TABLE IF NOT EXISTS sinais(nome TEXT PRIMARY KEY, t REAL, dados TEXT)",
                  "CREATE TABLE IF NOT EXISTS cota(dia TEXT PRIMARY KEY, usado INTEGER)"):
            self.con.execute(s)

    def _x(self, sql, p=()):
        with self.trava:
            cur = self.con.execute(sql, p)
            return cur.fetchall() if cur.description else cur.rowcount

    # --- quem publica ---
    def publicar(self, rede, tipo, dados, chave=None):
        """True = novo; False = a mesma mensagem (mesmo id da rede) já estava no barramento."""
        return self._x("INSERT OR IGNORE INTO eventos(t,rede,tipo,chave,dados) VALUES(?,?,?,?,?)",
                       (time.time(), rede, tipo, chave, json.dumps(dados, ensure_ascii=False))) == 1

    def sinal(self, nome, **dados):
        self._x("INSERT INTO sinais VALUES(?,?,?) ON CONFLICT(nome) DO UPDATE SET t=excluded.t, dados=excluded.dados",
                (nome, time.time(), json.dumps(dados, ensure_ascii=False)))

    def ver_sinal(self, nome, max_s=VIVO_S):
        r = self._x("SELECT t,dados FROM sinais WHERE nome=?", (nome,))
        return json.loads(r[0][1]) if r and time.time() - r[0][0] <= max_s else None

    def limpar(self):
        self._x("DELETE FROM eventos WHERE t<?", (time.time() - GUARDA_H * 3600,))

    # --- quem lê ---
    def comecar(self, leitor, volta_s=120):
        """Onde o leitor começa: de onde parou, mas nunca com mensagem mais velha que volta_s."""
        r = self._x("SELECT n FROM leitores WHERE nome=?", (leitor,))
        velho = self._x("SELECT COALESCE(MAX(n),0) FROM eventos WHERE t<?", (time.time() - volta_s,))[0][0]
        n = max(r[0][0] if r else 0, velho); self.confirmar(leitor, n)
        return n

    def ler(self, depois, limite=200):
        return [dict(n=n, t=t, rede=r, tipo=k, dados=json.loads(d)) for n, t, r, k, d in
                self._x("SELECT n,t,rede,tipo,dados FROM eventos WHERE n>? ORDER BY n LIMIT ?", (depois, limite))]

    def confirmar(self, leitor, n):
        self._x("INSERT INTO leitores VALUES(?,?,?) ON CONFLICT(nome) DO UPDATE SET n=excluded.n, t=excluded.t", (leitor, n, time.time()))

    def ultimo_leitor(self):
        return self._x("SELECT COALESCE(MAX(t),0) FROM leitores")[0][0]

    def mensagens(self, segundos):
        return [json.loads(d) for (d,) in self._x("SELECT dados FROM eventos WHERE tipo='mensagem' AND t>? ORDER BY n", (time.time() - segundos,))]


class CotaYouTube:
    """Só vale quando a RESERVA (API oficial) entra; a leitura normal do YouTube não gasta cota (chat_youtube_web.py).
    Teto diário do que o CHAT pode gastar. O resto das 10.000 unidades fica para publicar vídeo.
    Chat andando: lê a cada 10 s. Chat parado: 20 e depois 30 s. Se o ritmo for estourar o teto antes do fim da live,
    espaça sozinho em vez de ficar cego. A conta vale entre reaberturas (o dia vira à meia-noite do Pacífico, 08:00 em Lisboa)."""
    LEITURA = 5

    def __init__(self, barramento=None, teto=None, horas=None, agora=time.time):
        self.b, self.agora = barramento or Barramento(), agora
        self.teto = int(teto or os.environ.get("COACH_COTA_CHAT", 6500))
        self.horas = float(horas or os.environ.get("COACH_LIVE_HORAS", 7))
        self.reserva = 200 * self.horas                     # espectadores (120/h) + procurar live (60/h), com folga
        self.ritmo = (self.teto - self.reserva) / (self.horas * 3600)   # unidades por segundo que cabem o dia todo
        self.balde = self.cheio = 600.0                     # folga para conversa animada (~30 min a 10 s)
        self.t = self.agora()

    @staticmethod
    def _pacifico(t):
        from zoneinfo import ZoneInfo
        return datetime.fromtimestamp(t, ZoneInfo("America/Los_Angeles"))

    def renova_em(self):
        d = self._pacifico(self.agora())
        meia = (d.replace(tzinfo=None) + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        return max(60.0, (meia.replace(tzinfo=d.tzinfo) - d).total_seconds() + 60)

    def usado(self):
        r = self.b._x("SELECT usado FROM cota WHERE dia=?", (f"{self._pacifico(self.agora()):%Y-%m-%d}",))
        return r[0][0] if r else 0

    def gastar(self, unidades, chat=False):
        self.b._x("INSERT INTO cota VALUES(?,?) ON CONFLICT(dia) DO UPDATE SET usado=usado+excluded.usado",
                  (f"{self._pacifico(self.agora()):%Y-%m-%d}", unidades))
        if chat:
            self._encher(); self.balde -= unidades

    def _encher(self):
        n = self.agora(); self.balde = min(self.cheio, self.balde + (n - self.t) * self.ritmo); self.t = n

    def acabou(self):
        return self.usado() + self.LEITURA > self.teto

    def espera(self, parado_s):
        """Segundos até a próxima leitura; parado_s = há quanto tempo não chega mensagem."""
        base = 10 if parado_s < 180 else 20 if parado_s < 900 else 30
        self._encher()
        falta = self.LEITURA - self.balde
        return max(base, falta / self.ritmo if falta > 0 else 0)


def workers_vivos(b):
    return b.ver_sinal("supervisor") is not None


def garantir_workers(b=None, espera_s=15):
    """Abre os workers se ninguém abriu ainda. Processo à parte: fechar a Rita não derruba a leitura."""
    b = b or Barramento()
    if workers_vivos(b):
        return True
    log = open(BANCO.parent / "workers.log", "a", encoding="utf-8")
    subprocess.Popen([sys.executable, str(AQUI / "workers_chat.py")], cwd=str(AQUI), stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    fim = time.time() + espera_s
    while time.time() < fim:
        if workers_vivos(b):
            return True
        time.sleep(0.3)
    return False


class ClienteChat:
    def __init__(self, nome, ao_receber, ao_entrar=None, ao_status=None, barramento=None, reabrir=True):
        self.nome, self.b, self.reabrir = nome, barramento or Barramento(), reabrir
        self.ao_receber, self.ao_entrar, self.ao_status = ao_receber, ao_entrar or (lambda n: None), ao_status or (lambda r, s: None)
        self.parar = threading.Event()

    def iniciar(self):
        self.n = self.b.comecar(self.nome)
        for rede, d in self.b._x("SELECT rede,dados FROM eventos WHERE n IN (SELECT MAX(n) FROM eventos WHERE tipo='status' AND n<=? GROUP BY rede)", (self.n,)):
            self.ao_status(rede, json.loads(d)["texto"])     # como cada rede está agora
        threading.Thread(target=self._laco, daemon=True).start()
        return self

    def passo(self):
        evs = self.b.ler(self.n)
        msgs = [e["dados"] for e in evs if e["tipo"] == "mensagem"]
        if msgs:
            self.ao_receber(msgs)
        for e in evs:
            if e["tipo"] == "entrou":
                self.ao_entrar(e["dados"]["nome"])
            elif e["tipo"] == "status":
                self.ao_status(e["rede"], e["dados"]["texto"])
        if evs:
            self.n = evs[-1]["n"]; self.b.confirmar(self.nome, self.n)   # só depois de entregar
        return len(evs)

    def _laco(self):
        bate = olha = 0
        while not self.parar.wait(0.25):
            try:
                self.passo(); t = time.time()
                if t - bate > 10:
                    bate = t; self.b.confirmar(self.nome, self.n)
                if self.reabrir and t - olha > 30:
                    olha = t
                    if not workers_vivos(self.b):
                        print("⚠️ Barramento do chat: workers fechados, abrindo de novo.", flush=True); garantir_workers(self.b)
            except Exception as e:
                print(f"⚠️ Barramento do chat: {type(e).__name__}: {str(e)[:100]}", flush=True); time.sleep(2)
