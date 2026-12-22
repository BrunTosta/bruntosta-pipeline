"""Troca automática de cena no OBS pela fase do cliente do LoL (09/12, Bruno: "Sim, liga").
ChampSelect → "Seleção" | GameStart/InProgress/Reconnect → "BrunTosta" | PreEndOfGame/WaitingForStats/EndOfGame → "Pós-jogo"
(depois do fim, o painel é preenchido com a partida nova da Riot, tentando por até ~6 min) | Matchmaking/ReadyCheck → "BrunTosta".
Lobby/None não trocam (o pós-jogo fica no ar enquanto ele comenta). Só troca se a cena atual for uma das três
(se ele estiver em outra cena, respeita). Liga junto com a Rita (coach_live); COACH_CENAS_AUTO=0 desliga.
REC automático (09/12, Bruno: "pode fazer tudo"): na seleção, se o OBS não estiver gravando, começa a gravar; depois do
fim da partida, para sozinho após COACH_REC_POS_S (padrão 180 s) — só para gravação que ELE começou (se o Bruno deu REC à
mão, não mexe). Nova seleção cancela a parada. COACH_REC_AUTO=0 desliga só o REC.
Sozinho: python cenas_auto.py  |  teste sem jogo: python cenas_auto.py teste"""
import os, random, socket, sys, threading, time
from pathlib import Path

P = Path(__file__).resolve().parent
NOSSAS = ("Seleção", "BrunTosta", "Pós-jogo", "Começando")   # 20/12: sai sozinho da tela de início
EM_PARTIDA = ("GameStart", "InProgress", "Reconnect")
FASE_CENA = {"ChampSelect": "Seleção", "GameStart": "BrunTosta", "InProgress": "BrunTosta", "Reconnect": "BrunTosta",
             "PreEndOfGame": "Pós-jogo", "WaitingForStats": "Pós-jogo", "EndOfGame": "Pós-jogo",
             "Matchmaking": "BrunTosta", "ReadyCheck": "BrunTosta"}
PERG_SEL = ["O Veigar funciona nessa composição?", "Qual é o plano pra essa partida?", "Quem você tem medo de enfrentar aqui?",
            "Essa composição ganha no começo ou no final?", "O que você vai provar nessa partida?"]
PERG_POS = ["O que decidiu essa partida?", "Qual foi o seu melhor lance?", "Onde você errou?", "O time ajudou ou atrapalhou?",
            "Jogaria de novo com esse campeão?"]


def log(msg):
    print(f"🎬 {msg}", flush=True)


def partida_2999_aberta() -> bool:
    """18/12: porta 2999 só abre dentro do League of Legends.exe (partida ativa, nunca em ChampSelect)."""
    try:
        with socket.create_connection(("127.0.0.1", 2999), timeout=0.6):
            return True
    except OSError:
        return False


class Cenas:
    def __init__(self, intervalo=1.0):
        from selecao import Selecao
        from obs_cmd import Cmd
        self.sel, self.obs, self.intervalo = Selecao(), Cmd(), intervalo
        self.fase_ant = None; self.ultima_partida = None
        self.rec_auto = os.environ.get("COACH_REC_AUTO", "1") == "1"
        self.rec_nosso = False; self.parar_em = None
        self.rec_pos = float(os.environ.get("COACH_REC_POS_S", "180"))
        self.ultima_revalidacao = 0.0

    def gravando(self):
        return bool(self.obs.req("GetRecordStatus").get("outputActive"))

    def rec_iniciar(self):
        self.parar_em = None
        if not self.rec_auto:
            return
        try:
            if not self.gravando():
                self.obs.req("StartRecord"); self.rec_nosso = True; log("REC ● gravação iniciada na seleção")
        except Exception as e:
            log(f"não consegui iniciar o REC ({str(e)[:60]}) — a Rita avisa se a partida começar sem gravar")

    def rec_checar_parada(self):
        if self.parar_em and time.time() >= self.parar_em:
            self.parar_em = None
            try:
                if self.rec_nosso and self.gravando():
                    self.obs.req("StopRecord"); log("REC ■ gravação parada depois do pós-jogo")
            except Exception as e:
                log(f"não consegui parar o REC ({str(e)[:60]})")
            self.rec_nosso = False

    def cena_atual(self):
        return self.obs.req("GetCurrentProgramScene")["currentProgramSceneName"]

    def ir(self, cena, tira_pausa=False):
        """tira_pausa: 22/12, a "Pausa" (VOLTO JÁ) ficou 2h37 no ar e na gravação, com 2 partidas inteiras por baixo.
        Quando a partida COMEÇA, a Pausa sai sozinha; pausa posta no meio do jogo continua respeitada."""
        try:
            atual = self.cena_atual()
            if atual == cena or (atual not in NOSSAS and not (tira_pausa and atual == "Pausa")):
                return
            self.obs.req("SetCurrentProgramScene", {"sceneName": cena}); log(f"cena → {cena}")
        except Exception as e:
            log(f"OBS não respondeu ({str(e)[:60]}); tento na próxima fase"); self.obs.ws = None

    def preencher_pos(self):
        import molduras_obs
        sys.path.insert(0, str(P / "scripts")); import riot
        for _ in range(24):                                # até ~6 min: a Riot demora a liberar a partida
            try:
                mid = riot.partidas(riot.puuid(), n=1)[0]
                if mid != self.ultima_partida:
                    self.ultima_partida = mid; molduras_obs.pos(); return
            except Exception as e:
                log(f"Riot ainda sem a partida ({str(e)[:50]})")
            time.sleep(15)
        log("painel do pós-jogo não atualizou (Riot sem a partida nova)")

    def fase_mudou(self, fase):
        import molduras_obs
        if fase == "ChampSelect":
            self.rec_iniciar()
            molduras_obs.escreve("rita_pergunta.txt", "Rita  ·  " + random.choice(PERG_SEL))
        if fase == "EndOfGame" or (fase in ("PreEndOfGame", "WaitingForStats") and self.fase_ant == "InProgress"):
            molduras_obs.escreve("rita_pergunta_pos.txt", "Rita  ·  " + random.choice(PERG_POS))
            threading.Thread(target=self.preencher_pos, daemon=True, name="pos_jogo").start()
            if self.rec_nosso and self.parar_em is None:
                self.parar_em = time.time() + self.rec_pos
                log(f"REC para em {self.rec_pos:.0f} s (tempo do pós-jogo)")
        if fase in FASE_CENA:
            comecou = fase in ("GameStart", "InProgress") and self.fase_ant not in EM_PARTIDA
            self.ir(FASE_CENA[fase], tira_pausa=comecou)

    def revalidar_cena_jogo(self, fase, agora=None):
        """18/12: evita o bug da partida 5 perdida em 12/12 (11.100–11.900 s presos em 'Seleção' com jogo preto).
        Revalida a cada 5 s durante GameStart/InProgress/Reconnect ou com 127.0.0.1:2999 aberta."""
        agora = agora if agora is not None else time.time()
        if agora - self.ultima_revalidacao < 5.0:
            return False
        self.ultima_revalidacao = agora
        if not ((fase in EM_PARTIDA) or partida_2999_aberta()):
            return False
        try:
            if self.cena_atual() == "Seleção":
                self.obs.req("SetCurrentProgramScene", {"sceneName": "BrunTosta"})
                log("proteção 5s: cena presa em Seleção com partida ativa → BrunTosta")
                return True
        except Exception as e:
            log(f"revalidação OBS falhou ({str(e)[:60]})")
            self.obs.ws = None
        return False

    def rodar(self):
        try:   # partida anterior à sessão não conta como "nova"
            sys.path.insert(0, str(P / "scripts")); import riot
            self.ultima_partida = riot.partidas(riot.puuid(), n=1)[0]
        except Exception:
            pass
        log("troca automática de cena ligada (Seleção / BrunTosta / Pós-jogo)")
        while True:
            fase = self.sel.fase()
            if fase and fase != self.fase_ant:
                try:
                    self.fase_mudou(fase)
                except Exception as e:
                    log(f"erro na troca ({str(e)[:80]})")
                self.fase_ant = fase
            self.revalidar_cena_jogo(fase)
            self.rec_checar_parada()
            time.sleep(self.intervalo)

    def iniciar(self):
        threading.Thread(target=self.rodar, daemon=True, name="Cenas OBS").start(); return self


def iniciar_se_ligado():
    if os.environ.get("COACH_CENAS_AUTO", "1") != "1":
        return None
    try:
        return Cenas().iniciar()
    except Exception as e:
        log(f"troca automática desligada ({str(e)[:80]})"); return None


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "teste":
        c = Cenas(); orig = c.cena_atual(); log(f"cena atual: {orig}")
        for f in ("ChampSelect", "InProgress", "WaitingForStats"):
            c.ir(FASE_CENA[f]); time.sleep(2); log(f"{f}: agora em {c.cena_atual()}")
        c.obs.req("SetCurrentProgramScene", {"sceneName": orig}); log(f"voltei para {orig}")
        log(f"gravando agora? {c.gravando()} (teste não liga o REC)")
    else:
        Cenas().rodar()
