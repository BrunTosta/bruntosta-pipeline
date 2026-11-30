"""partida_cs.py — 22/11: dados ao vivo do Counter-Strike 2 para a Rita e o Gomes (mesma interface do partida.py).

O CS2 manda o estado do jogo por HTTP (Game State Integration, recurso OFICIAL da Valve, sem risco de VAC) para
http://127.0.0.1:3000 sempre que algo muda. O arquivo que liga isso fica na pasta do jogo:
  ...\\Counter-Strike Global Offensive\\game\\csgo\\cfg\\gamestate_integration_bruntosta.cfg
(o CS2 só lê esse arquivo ao abrir: depois de instalar, feche e abra o jogo).

Só DADOS REAIS: kill, morte, rodada, placar, bomba e dinheiro vêm do próprio jogo; nada é inventado.
Teste sem o jogo: .venv\\Scripts\\python.exe -m pytest tests\\test_partida_cs.py -q
"""
import json
import os
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORTA = int(os.environ.get("COACH_CS_PORTA", "3000"))
TOKEN = "bruntosta_rita_gomes"
JOGO = "Counter-Strike 2"
SEM_DADOS_S = 90.0      # sem nenhum POST do CS por 90 s → fora de partida (o CS manda heartbeat a cada 30 s)

CFG_GSI = f'''"BrunTosta Rita e Gomes"
{{
 "uri" "http://127.0.0.1:{PORTA}"
 "timeout" "5.0"
 "buffer"  "0.1"
 "throttle" "0.5"
 "heartbeat" "30.0"
 "auth" {{ "token" "{TOKEN}" }}
 "data"
 {{
   "provider"            "1"
   "map"                 "1"
   "round"               "1"
   "player_id"           "1"
   "player_state"        "1"
   "player_weapons"      "1"
   "player_match_stats"  "1"
   "bomb"                "1"
 }}
}}
'''

LADO = {"CT": "CT (contra-terroristas)", "T": "TR (terroristas)"}
MODO = {"competitive": "competitivo", "premier": "Premier", "casual": "casual", "deathmatch": "deathmatch",
        "wingman": "wingman (2x2)", "gungameprogressive": "corrida armada", "scrimcomp2v2": "wingman (2x2)"}
MULTI = {2: "DOUBLE KILL", 3: "TRIPLE KILL", 4: "QUADRA KILL", 5: "ACE"}


def _arma(nome: str) -> str:
    return (nome or "").replace("weapon_", "").upper()


class _Receptor(BaseHTTPRequestHandler):
    alvo = None

    def do_POST(self):
        try:
            corpo = self.rfile.read(int(self.headers.get("Content-Length", 0) or 0))
            d = json.loads(corpo.decode("utf-8", "replace"))
            if (d.get("auth") or {}).get("token") == TOKEN and self.alvo is not None:
                self.alvo._receber(d)
        except Exception:
            pass
        self.send_response(200)
        self.end_headers()

    def log_message(self, *a):
        pass


class Partida:
    """Mesmos nomes que o coach_live usa do partida.py: dados, eu, gt, meu_time, atualizar(), resumo(), ficha(),
    completo(), retrato(), estado_compra(), inimigos_mortos()."""

    def __init__(self, servidor=True):
        self.dados = None
        self.eu = {}
        self.meu_nick = ""
        self.meu_time = ""
        self.gt = 0.0
        self.linha = deque(maxlen=12)
        self.terminou = None
        self.teve_jogo = False
        self.runas = None            # (LoL) o coach lê; no CS não existe
        self.proximo = {}            # (LoL) objetivos com hora de nascer; no CS não existe
        self._trava = threading.Lock()
        self._ultimo = None          # último JSON recebido
        self._ultimo_t = 0.0
        self._antes = None           # estado já interpretado (para achar o que mudou)
        self._inicio = None
        self._kills_rodada_max = 0
        if servidor:
            self._ligar_servidor()

    # ---------- servidor HTTP que o CS2 chama ----------
    def _ligar_servidor(self):
        _Receptor.alvo = self
        try:
            self._srv = ThreadingHTTPServer(("127.0.0.1", PORTA), _Receptor)
        except OSError as e:
            print(f"⚠️ CS2: porta {PORTA} ocupada ({e}); sem dados do jogo.", flush=True)
            return
        threading.Thread(target=self._srv.serve_forever, daemon=True).start()
        print(f">>> CS2: esperando os dados do jogo em 127.0.0.1:{PORTA}", flush=True)

    def _receber(self, d: dict):
        with self._trava:
            self._ultimo, self._ultimo_t = d, time.time()

    # ---------- leitura ----------
    def _eu_mesmo(self, d) -> bool:
        """Quando o Bruno morre, o bloco 'player' passa a ser quem ele está assistindo."""
        prov = (d.get("provider") or {}).get("steamid")
        pl = (d.get("player") or {}).get("steamid")
        return not prov or not pl or prov == pl

    def _monta_eu(self, d) -> dict:
        pl = d.get("player") or {}
        if not self._eu_mesmo(d):
            # está assistindo outro: o Bruno está morto nesta rodada
            base = dict(self.eu or {})
            base["isDead"] = True
            base["assistindo"] = pl.get("name", "")
            base["respawnTimer"] = 15
            return base
        st = pl.get("state") or {}
        ms = pl.get("match_stats") or {}
        armas = (pl.get("weapons") or {}).values()
        ativa = next((w for w in armas if w.get("state") == "active"), {})
        return {
            "championName": "CS2", "position": "", "respawnTimer": 15 if int(st.get("health", 100) or 0) <= 0 else 0,
            "nome": pl.get("name", ""),
            "team": pl.get("team", ""),
            "isDead": int(st.get("health", 100) or 0) <= 0,
            "vida": int(st.get("health", 0) or 0),
            "colete": int(st.get("armor", 0) or 0),
            "capacete": bool(st.get("helmet")),
            "dinheiro": int(st.get("money", 0) or 0),
            "kills_rodada": int(st.get("round_kills", 0) or 0),
            "hs_rodada": int(st.get("round_killhs", 0) or 0),
            "valor_equip": int(st.get("equip_value", 0) or 0),
            "flash": int(st.get("flashed", 0) or 0),
            "kills": int(ms.get("kills", 0) or 0),
            "assists": int(ms.get("assists", 0) or 0),
            "deaths": int(ms.get("deaths", 0) or 0),
            "mvps": int(ms.get("mvps", 0) or 0),
            "arma": _arma(ativa.get("name", "")),
            "armas": [_arma(w.get("name", "")) for w in armas if w.get("type") not in ("Knife", "C4")],
        }

    def atualizar(self) -> list:
        """Devolve os acontecimentos NOVOS: [(importancia 0-100, texto, emocao 1-5)]."""
        with self._trava:
            d, t = self._ultimo, self._ultimo_t
        if not d or not d.get("map") or time.time() - t > SEM_DADOS_S:
            if self.dados is not None:
                self.teve_jogo = True
            self.dados, self.eu = None, {}
            self._antes = None
            return []
        self.eu = self._monta_eu(d)
        # o coach mede "tomou dano" por activePlayer.championStats (formato da Riot): traduz a vida do CS para ele
        self.dados = {**d, "activePlayer": {"championStats": {"currentHealth": 0 if self.eu.get("isDead") else self.eu.get("vida", 0),
                                                               "maxHealth": 100}, "currentGold": self.eu.get("dinheiro", 0)},
                      "allPlayers": []}
        self.meu_nick = self.eu.get("nome", "")
        self.meu_time = self.eu.get("team", "") or self.meu_time
        if self._inicio is None:
            self._inicio = time.time()
        self.gt = time.time() - self._inicio
        novos = self._novidades(d)
        for imp, txt, _ in novos:
            self.linha.append((self.gt, txt))
        return novos

    def _foto(self, d) -> dict:
        m = d.get("map") or {}
        r = d.get("round") or {}
        return {"rodada": int(m.get("round", 0) or 0), "fase_mapa": m.get("phase", ""), "fase": r.get("phase", ""),
                "bomba": r.get("bomb", "") or (d.get("bomb") or {}).get("state", ""), "venceu": r.get("win_team", ""),
                "ct": int((m.get("team_ct") or {}).get("score", 0) or 0), "t": int((m.get("team_t") or {}).get("score", 0) or 0),
                "eu": dict(self.eu)}

    def _placar(self, f) -> str:
        nos = f["ct"] if self.meu_time == "CT" else f["t"]
        eles = f["t"] if self.meu_time == "CT" else f["ct"]
        return f"{nos} x {eles}"

    def _novidades(self, d) -> list:
        f = self._foto(d)
        a, self._antes = self._antes, f
        if a is None:
            m = d.get("map") or {}
            return [(30, f"Começou a acompanhar o CS2: {MODO.get(m.get('mode', ''), m.get('mode', '?'))} no mapa "
                         f"{(m.get('name') or '?').replace('de_', '').title()}, você está no lado "
                         f"{LADO.get(self.meu_time, self.meu_time or '?')}, placar {self._placar(f)}.", 2)]
        out = []
        eu, ea = f["eu"], a["eu"]
        mesmo = self._eu_mesmo(d)
        # kills do Bruno
        if mesmo and eu.get("kills", 0) > ea.get("kills", 0):
            kr = eu.get("kills_rodada", 0)
            hs = eu.get("hs_rodada", 0) > ea.get("hs_rodada", 0)
            arma = eu.get("arma") or "?"
            if kr >= 2 and kr in MULTI:
                out.append((90 if kr >= 4 else 75, f"{MULTI[kr]}! VOCÊ fez {kr} kills nesta rodada (agora com {arma}).", 5 if kr >= 4 else 4))
            else:
                out.append((55, f"VOCÊ pegou a kill{' de HEADSHOT' if hs else ''} com {arma}.", 3))
        # morte do Bruno
        if eu.get("deaths", 0) > ea.get("deaths", 0) or (eu.get("isDead") and not ea.get("isDead")):
            if not ea.get("isDead"):
                out.append((50, "VOCÊ morreu nesta rodada." + (f" Agora está assistindo {eu.get('assistindo')}." if eu.get("assistindo") else ""), 2))
        # rodada
        if f["fase"] != a["fase"]:
            if f["fase"] == "freezetime":
                out.append((15, f"Rodada {f['rodada'] + 1} vai começar (tempo de compra). VOCÊ tem ${eu.get('dinheiro', 0)}. "
                                f"Placar {self._placar(f)}.", 1))
            elif f["fase"] == "live":
                arm = ", ".join(eu.get("armas") or []) or "só pistola/faca"
                out.append((15, f"Rodada valendo! VOCÊ saiu com: {arm}.", 2))
            elif f["fase"] == "over" and f["venceu"]:
                ganhou = f["venceu"] == self.meu_time
                out.append((65, f"{'Seu time GANHOU' if ganhou else 'Seu time PERDEU'} a rodada. Placar {self._placar(f)}.", 4 if ganhou else 2))
        # bomba
        if f["bomba"] != a["bomba"]:
            txt = {"planted": "A BOMBA FOI PLANTADA!", "defused": "A bomba foi DESARMADA!", "exploded": "A bomba EXPLODIU!"}.get(f["bomba"])
            if txt:
                out.append((70, txt, 4))
        # MVP
        if eu.get("mvps", 0) > ea.get("mvps", 0):
            out.append((60, "VOCÊ foi o MVP da rodada!", 4))
        # vida baixa e vivo
        if mesmo and not eu.get("isDead") and 0 < eu.get("vida", 0) <= 25 < ea.get("vida", 100):
            out.append((40, f"VOCÊ está com só {eu['vida']} de vida.", 3))
        # fim do mapa
        if f["fase_mapa"] == "gameover" and a["fase_mapa"] != "gameover":
            nos, eles = (f["ct"], f["t"]) if self.meu_time == "CT" else (f["t"], f["ct"])
            self.terminou = "VITÓRIA" if nos > eles else "DERROTA" if nos < eles else "EMPATE"
            out.append((95, f"FIM DE JOGO: {self.terminou}, {nos} x {eles}.", 5 if nos > eles else 2))
        return out

    # ---------- textos para a IA ----------
    def _mm(self, t):
        return f"{int(t // 60)}:{int(t % 60):02d}"

    def resumo(self) -> str:
        if not self.dados:
            return "[JOGO CS2 fora de partida]"
        f = self._foto(self.dados)
        eu = self.eu
        m = self.dados.get("map") or {}
        estado = (f"MORTO nesta rodada" + (f" (assistindo {eu.get('assistindo')})" if eu.get("assistindo") else "")
                  if eu.get("isDead") else f"VIVO, vida {eu.get('vida', 0)}, colete {eu.get('colete', 0)}")
        return (f"[JOGO CS2 {MODO.get(m.get('mode', ''), m.get('mode', '?'))} | mapa {(m.get('name') or '?').replace('de_', '')} | "
                f"rodada {f['rodada'] + 1} ({f['fase'] or '?'}) | lado {self.meu_time or '?'} | placar {self._placar(f)} | {estado} | "
                f"KDA {eu.get('kills', 0)}/{eu.get('deaths', 0)}/{eu.get('assists', 0)} | MVPs {eu.get('mvps', 0)} | "
                f"${eu.get('dinheiro', 0)} | arma {eu.get('arma') or '?'}]")

    def ficha(self) -> str:
        if not self.dados:
            return "[PARTIDA CS2] fora de partida agora."
        return (f"[PARTIDA de COUNTER-STRIKE 2, dados oficiais do jogo] {self.resumo()} "
                f"Armas: {', '.join(self.eu.get('armas') or []) or 'nenhuma'}.")

    def completo(self) -> str:
        if not self.dados:
            return "Fora de partida: não há dados do CS2 agora."
        linhas = [self.ficha()]
        if self.linha:
            linhas.append("Últimos acontecimentos (os ÚNICOS que aconteceram; não invente outros): "
                          + " | ".join(f"há {int(self.gt - t)} s: {txt}" for t, txt in list(self.linha)[-8:]))
        linhas.append("O jogo NÃO informa quem matou o jogador, nem o que os outros jogadores fizeram: não invente.")
        return "\n".join(linhas)

    def retrato(self) -> str:
        return self.completo()

    def estado_compra(self) -> dict:
        return {"ouro": self.eu.get("dinheiro", 0), "itens": tuple(sorted(self.eu.get("armas") or [])), "nomes": ()}

    def inimigos_mortos(self) -> list:
        return []


def instalar_cfg(pasta_cs=None) -> str:
    """Grava o arquivo da Game State Integration na pasta cfg do CS2 (precisa reabrir o jogo depois)."""
    from pathlib import Path
    pasta = Path(pasta_cs or r"C:\Program Files (x86)\Steam\steamapps\common\Counter-Strike Global Offensive\game\csgo\cfg")
    alvo = pasta / "gamestate_integration_bruntosta.cfg"
    alvo.write_text(CFG_GSI, encoding="utf-8")
    return str(alvo)


if __name__ == "__main__":
    import sys
    if "--instalar" in sys.argv:
        print("instalado:", instalar_cfg())
    else:
        p = Partida()
        print("Ouvindo o CS2. Ctrl+C para sair.")
        while True:
            for ev in p.atualizar():
                print(ev)
            time.sleep(0.5)
