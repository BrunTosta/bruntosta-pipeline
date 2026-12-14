"""partida.py — lê a API ao vivo do LoL (porta 2999) e transforma em FATOS CLAROS para a IA.

Problema que resolve (Bruno, 09/11): mandar a "foto" crua da partida fazia a IA adivinhar e inventar
("o Brand passou mal / foi abatido" quando ele só tinha voltado à base). Aqui o código interpreta antes:
- vivo / morto (e quanto falta para renascer), vida e mana em %
- base: comprar item só é possível na base → compra = está na base; vida+mana enchendo de repente também
- linha do tempo dos acontecimentos com o NOME DO CAMPEÃO (a API dá o nick do jogador) e "há X s"
- inimigos/aliados por rota, quem está forte/fraco, objetivos, loja real (loja.py)
"""
import re
import time
from collections import Counter, deque

import requests
import urllib3

import loja

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
URL = "https://127.0.0.1:2999/liveclientdata/allgamedata"
ROTA = {"TOP": "top", "JUNGLE": "jungle", "MIDDLE": "mid", "BOTTOM": "bot", "UTILITY": "suporte"}
MULTI = {2: "double kill", 3: "triple kill", 4: "quadra kill", 5: "pentakill"}
DRAGAO = {"Fire": "Dragão Infernal", "Water": "Dragão do Oceano", "Earth": "Dragão da Montanha",
          "Air": "Dragão das Nuvens", "Hextech": "Dragão Hextec", "Chemtech": "Dragão Quimtec", "Elder": "Dragão Ancião"}
NASCE = {"Dragão": 300.0, "Barão": 1200.0}
RENASCE = {"DragonKill": ("Dragão", 300.0), "BaronKill": ("Barão", 360.0)}


def _nome(n: str) -> str:
    return (n or "").split("#")[0].strip()


def descrever_estrutura(nome: str, inibidor: bool = False) -> str:
    """Rota e posição da torre/inibidor pelo ID da Riot.
    Formato novo (visto em 16/11): Turret_TOrder_L2_P3_... → L0 = bot, L1 = mid, L2 = top (conferido pelos campeões
    que derrubaram cada torre); P3 = externa, P2 = interna, P1 = do inibidor, P4/P5 = do Nexus.
    Formato antigo: Turret_T1_L_03_A → L = top, C = mid, R = bot."""
    nome = nome or ""
    m = re.search(r"_L(\d)_P(\d)", nome)
    if m:
        rota = {"0": "do bot", "1": "do mid", "2": "do top"}.get(m.group(1), "")
        pos = m.group(2)
        if inibidor:
            return f"o inibidor {rota}".strip()
        if pos in ("4", "5"):
            return "uma torre do Nexus"
        tipo = {"3": "externa", "2": "interna", "1": "do inibidor"}.get(pos, "")
        return f"a torre {tipo} {rota}".replace("  ", " ").strip()
    m = re.search(r"_(L|C|R)[_\d]", nome)
    rota = {"L": "do top", "C": "do mid", "R": "do bot"}.get(m.group(1), "") if m else ""
    return f"o inibidor {rota}".strip() if inibidor else f"a torre {rota}".strip()


def buscar():
    try:
        r = requests.get(URL, verify=False, timeout=1.5)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


class Partida:
    def __init__(self):
        self.dados = None
        self.eu = {}
        self.meu_nick = ""
        self.meu_time = ""
        self.gt = 0.0
        self.linha = deque(maxlen=12)      # (game_time, texto)
        self.ultimo_evento = -1
        self.itens_antes = None
        self.vida_antes = None
        self.nivel_antes = 0
        self.base_ate = 0.0                # até quando consideramos "está na base"
        self.base_motivo = ""
        self.proximo = dict(NASCE)
        self.runas = None
        self.terminou = None               # "VITÓRIA" / "DERROTA"
        self.teve_jogo = False             # 21/11: já houve dados desta partida (para saber que ela acabou sem GameEnd)
        self.sequencia = 0                 # kills seguidas do Bruno sem morrer
        self._arq_auditoria = None
        self._ultima_foto = 0.0

    def _auditar(self, registro: dict):
        """Guarda o dado cru da Riot ao lado do que o coach entendeu, para conferir depois da partida
        (trabalho\\coach_lol\\auditoria\\AAAAMMDD_HHMM.jsonl)."""
        try:
            if self._arq_auditoria is None:
                from datetime import datetime
                from pathlib import Path
                pasta = Path(__file__).resolve().parent / "trabalho" / "coach_lol" / "auditoria"
                pasta.mkdir(parents=True, exist_ok=True)
                self._arq_auditoria = pasta / f"{datetime.now():%Y%m%d_%H%M}.jsonl"
            import json
            registro = {"game_time": round(self.gt, 1), **registro}
            with open(self._arq_auditoria, "a", encoding="utf-8") as f:
                f.write(json.dumps(registro, ensure_ascii=False) + "\n")
        except Exception:
            pass

    # ---------- quem é quem ----------
    def _jogador(self, nome):
        n = _nome(nome)
        for p in (self.dados or {}).get("allPlayers", []):
            if n and n in {_nome(p.get(k, "")) for k in ("riotIdGameName", "riotId", "summonerName")}:
                return p
        return None

    def _sou_eu(self, nome) -> bool:
        """05/12: o nome do evento às vezes não bate com o nick do activePlayer (vinha "Seu aliado VOCÊ (Veigar)
        morreu" e a Rita falava "Seu aliado Veigar morreu"). Vale o nick OU ser o mesmo jogador da lista."""
        n = _nome(nome)
        return bool(n) and (n == self.meu_nick or (bool(self.eu) and self._jogador(nome) is self.eu))

    def campeao(self, nome) -> str:
        p = self._jogador(nome)
        if p:
            return "VOCÊ (" + p.get("championName", "?") + ")" if p is self.eu else p.get("championName", "?")
        b = (nome or "").lower()
        if b.startswith("turret"):
            return "uma torre"
        if "minion" in b:
            return "os minions"
        if b.startswith("sru_") or "baron" in b or "dragon" in b:
            return "um monstro da selva"
        return _nome(nome) or "alguém"

    def time_de(self, nome) -> str:
        p = self._jogador(nome)
        if p:
            return p.get("team", "")
        b = nome or ""
        if "_T1_" in b or "T100" in b:
            return "ORDER"
        if "_T2_" in b or "T200" in b:
            return "CHAOS"
        return ""

    def lado(self, nome) -> str:
        t = self.time_de(nome)
        return "nosso time" if t and t == self.meu_time else "time inimigo" if t else "neutro"

    def _time_estrutura(self, nome: str) -> str:
        """Extrai o dono da estrutura do ID oficial (Turret_T1/T2, Barracks_T1/T2)."""
        # 16/11: a Riot passou a mandar "Turret_TOrder_L2_P3_..." / "Inhib_TChaos_L0_P1_..."
        m = re.search(r"(?:^|_)T(Order|Chaos)(?:_|$)", nome or "", flags=re.I)
        if m:
            return m.group(1).upper()
        m = re.search(r"(?:^|_)T([12])(?:_|$)", nome or "", flags=re.I)
        return {"1": "ORDER", "2": "CHAOS"}.get(m.group(1), "") if m else ""

    def estado_compra(self) -> dict:
        """Snapshot mínimo para invalidar conselho se uma compra ocorrer enquanto a IA pensa."""
        itens = Counter()
        nomes = {}
        for item in self.eu.get("items", []):
            if item.get("consumable"):
                continue
            iid = str(item.get("itemID"))
            itens[iid] += max(1, int(item.get("count", 1) or 1))
            nomes[iid] = item.get("displayName", iid)
        return {
            "ouro": int((self.dados or {}).get("activePlayer", {}).get("currentGold", 0) or 0),
            "itens": tuple(sorted(itens.items())),
            "nomes": tuple(sorted((iid, nomes[iid], qtd) for iid, qtd in itens.items())),
        }

    # ---------- atualização (chamar a cada ~0,5 s) ----------
    SEM_API_S = 6.0          # 21/11: API do jogo sumiu por 6 s → a partida acabou (antes os dados velhos ficavam para sempre)
    CONGELADO_S = 20.0       # relógio do jogo parado 20 s com a API respondendo → tela de fim / saiu da partida

    def _sem_partida(self):
        """Esquece o retrato da partida (a Rita e o Gomes não podem comentar um jogo que não existe mais)."""
        if self.dados is not None and self.gt > 60:
            self.teve_jogo = True
            try:                                 # 24/11: último retrato real, para o aviso de FIM DA PARTIDA
                self.ultimo_resumo = self.resumo()
            except Exception:
                self.ultimo_resumo = ""
            try:                                 # 21/11: placar final vira lembrança para as próximas partidas
                import lembrancas
                if lembrancas.LIGADO:
                    lembrancas.salvar(lembrancas.registro_da_api(self))
            except Exception:
                pass
        self.dados, self.eu = None, {}

    def atualizar(self) -> list:
        """Lê a API e devolve a lista de acontecimentos NOVOS: [(importancia 0-100, texto, emocao 1-5)]."""
        d = buscar()
        agora = time.time()
        if not d:
            self._falha_desde = getattr(self, "_falha_desde", None) or agora
            if self.dados is not None and agora - self._falha_desde >= self.SEM_API_S:
                self._sem_partida()
            return []
        self._falha_desde = None
        gt = float(d.get("gameData", {}).get("gameTime", 0))
        if gt != getattr(self, "_gt_visto", None):
            self._gt_visto, self._gt_mudou = gt, agora
        elif gt > 5 and agora - getattr(self, "_gt_mudou", agora) >= self.CONGELADO_S:   # gt≈0 = tela de carregamento
            self._sem_partida()
            return []
        self.dados = d
        ap = d.get("activePlayer", {})
        self.meu_nick = _nome(ap.get("riotIdGameName") or ap.get("riotId") or ap.get("summonerName"))
        self.eu = self._jogador(self.meu_nick) or {}
        self.meu_time = self.eu.get("team", "")
        self.gt = float(d.get("gameData", {}).get("gameTime", 0))
        novos = []
        agora = time.time()

        # runas (fixas desde o início)
        if self.runas is None:
            r = ap.get("fullRunes") or {}
            if r.get("keystone"):
                self.runas = (f"{r['keystone'].get('displayName')} ({r.get('primaryRuneTree', {}).get('displayName')} + "
                              f"{r.get('secondaryRuneTree', {}).get('displayName')})")

        # compras → está na base
        itens = Counter()
        nomes_itens = {}
        for item in self.eu.get("items", []):
            if item.get("consumable"):
                continue
            iid = str(item.get("itemID"))
            itens[iid] += max(1, int(item.get("count", 1) or 1))
            nomes_itens[iid] = item.get("displayName", iid)
        if self.itens_antes is not None:
            comprados = itens - self.itens_antes
            # 21/11: vender e DESFAZER a venda faz o item "voltar" ao inventário; isso não é compra
            # (20/11: a Rita disse "um Anel de Doran agora?" depois de o Bruno vender e desfazer; Riot: ITEM_SOLD + ITEM_UNDO).
            sumidos = getattr(self, "_sumidos", {})
            for iid in (self.itens_antes - itens):
                sumidos[iid] = agora
            self._sumidos = sumidos
            desfeitos = Counter({iid: q for iid, q in comprados.items() if agora - sumidos.get(iid, -1e9) < 20})
            comprados = comprados - desfeitos
            if comprados:
                self.base_ate = agora + 25
                lista_nomes = [nomes_itens[iid] for iid, qtd in comprados.items() for _ in range(qtd)]
                nomes = ", ".join(lista_nomes)
                self.base_motivo = f"comprou {nomes}"
                grande = [i for i in self.eu.get("items", [])
                          if str(i.get("itemID")) in comprados and i.get("price", 0) >= 2000]
                novos.append((35 if grande else 10, f"Você está na BASE e comprou: {nomes}.", 2 if grande else 1))
                self._auditar({"compra": lista_nomes, "ouro_depois": int(ap.get("currentGold", 0) or 0),
                               "itens_depois": dict(itens)})
        self.itens_antes = itens

        # vida/mana enchendo de repente com você vivo = voltou para a base (B)
        st = ap.get("championStats", {})
        vida = st.get("currentHealth", 0) / max(st.get("maxHealth", 1), 1)
        if (self.vida_antes is not None and not self.eu.get("isDead") and self.vida_antes < 0.6 and vida > 0.97
                and agora > self.base_ate):
            self.base_ate = agora + 25
            self.base_motivo = "vida encheu de uma vez (voltou de B)"
        if self.vida_antes is not None and vida < self.vida_antes - 0.1:
            self.base_ate = 0  # tomou dano: já saiu da base
        self.vida_antes = vida

        # foto do seu estado a cada 30 s (para conferir "vivo/morto/base" na auditoria)
        if agora - self._ultima_foto > 30:
            self._ultima_foto = agora
            self._auditar({"foto": self.resumo() if self.eu else "(sem jogador)"})

        # nível de ult
        nivel = ap.get("level", 0)
        if self.nivel_antes and nivel != self.nivel_antes and nivel in (6, 11, 16):
            novos.append((20, f"Você chegou ao nível {nivel} (ult mais forte).", 2))
        self.nivel_antes = nivel

        # eventos oficiais
        eventos = d.get("events", {}).get("Events", [])
        if self.ultimo_evento == -1:
            self.ultimo_evento = max((e.get("EventID", 0) for e in eventos), default=-1)
            if self.ultimo_evento == -1 and self.gt > 0:
                self.ultimo_evento = -2  # partida começou sem eventos ainda
        for ev in eventos:
            eid = ev.get("EventID", 0)
            if eid <= self.ultimo_evento:
                continue
            self.ultimo_evento = eid
            txt, imp, emo = (self._interpretar(ev) + (2,))[:3]
            self._auditar({"evento_cru": ev, "entendido": txt, "emocao": emo, "meu_time": self.meu_time,
                           "time_de_quem_fez": self.time_de(ev.get("KillerName", ""))})
            if txt and imp > 0:
                self.linha.append((ev.get("EventTime", self.gt), txt))
                if self.gt - ev.get("EventTime", self.gt) <= 10:
                    novos.append((imp, txt, emo))
        return novos

    def _interpretar(self, ev):
        n = ev.get("EventName", "")
        k = ev.get("KillerName", "")
        if n == "GameStart":
            return "A partida começou.", 0
        if n == "ChampionKill":
            vitima_nome, killer_nome = ev.get("VictimName", ""), k
            vitima, quem = self.campeao(vitima_nome), self.campeao(killer_nome)
            vitima_time, killer_time = self.time_de(vitima_nome), self.time_de(killer_nome)
            eu_matei = self._sou_eu(k)
            morri = self._sou_eu(vitima_nome)
            assist = any(self._sou_eu(a) for a in ev.get("Assisters", []))
            if vitima_time and killer_time and vitima_time == killer_time:
                return "Morte registrada, mas os lados vieram contraditórios; não narre.", 0, 1
            if eu_matei or morri or assist:
                self.base_ate = 0  # quem está lutando não está na base
            if morri:
                perdeu = self.sequencia
                self.sequencia = 0
                extra = f" Acabou a sequência de {perdeu} kills sem morrer." if perdeu >= 3 else ""
                if quem in ("uma torre", "os minions", "um monstro da selva"):
                    return f"VOCÊ morreu para {quem}, sem dar kill para ninguém.{extra}", 75, 1
                return f"VOCÊ morreu para o campeão inimigo {quem}.{extra}", 75, 1
            if eu_matei:
                self.sequencia += 1
                seq = f" (sequência de {self.sequencia} kills sem morrer)" if self.sequencia >= 3 else ""
                return f"VOCÊ pegou a kill no campeão inimigo {vitima}{seq}.", 70, 4 if self.sequencia >= 5 else 3 if self.sequencia >= 3 else 2
            if vitima_time and killer_time:
                if vitima_time == self.meu_time and killer_time != self.meu_time:
                    texto = f"Seu aliado {vitima} morreu para o campeão inimigo {quem}."
                elif vitima_time != self.meu_time and killer_time == self.meu_time:
                    texto = f"Seu aliado {quem} pegou a kill no campeão inimigo {vitima}."
                else:
                    return "Morte registrada, mas os lados vieram contraditórios; não narre.", 0, 1
            elif vitima_time:
                lado_vitima = "Nosso aliado" if vitima_time == self.meu_time else "O INIMIGO"
                texto = f"{lado_vitima} {vitima} morreu para {quem}."
            else:
                return "Morte registrada, mas não deu para confirmar quem era aliado ou inimigo; não narre.", 0, 1
            if assist:
                # 08/12 (Bruno: "boa jogada é descartada só porque não peguei a kill"): assistência agora é lance DELE
                # (começa com VOCÊ e importância 60, igual a kill), para a Rita reagir com a tela
                texto = "VOCÊ deu a assistência: " + texto[0].lower() + texto[1:]
                return texto, 60, 2
            return texto, 25, 1
        if n == "Multikill":
            m = MULTI.get(ev.get("KillStreak", 2), "multikill")
            n_kills = ev.get("KillStreak", 2)
            if self._sou_eu(k):
                return f"VOCÊ fez um {m.upper()}!", 80 + n_kills, {2: 3, 3: 4}.get(n_kills, 5)
            return f"{self.campeao(k)} ({self.lado(k)}) fez um {m}.", 50, 3 if self.lado(k) == "nosso time" else 2
        if n == "FirstBlood":
            r = ev.get("Recipient", "")
            meu = self._sou_eu(r)
            lado = self.lado(r)
            if lado == "neutro":
                return "First blood registrado, mas o lado não foi confirmado; não narre.", 0, 1
            return (f"FIRST BLOOD de {self.campeao(r)} — {lado}.", 60 if meu else 30, 3 if meu else 1)
        if n in RENASCE:
            nome_obj, espera = RENASCE[n]
            self.proximo[nome_obj] = ev.get("EventTime", self.gt) + espera
        if n == "DragonKill":
            tipo = DRAGAO.get(ev.get("DragonType", ""), "Dragão")
            nosso = self.lado(k) == "nosso time"
            emo = (4 if tipo == "Dragão Ancião" else 2) if nosso else 1
            return f"{self.lado(k).capitalize()} pegou o {tipo}" + (" (roubado!)" if ev.get("Stolen") == "True" else "") + ".", 55, emo
        if n == "BaronKill":
            return f"{self.lado(k).capitalize()} pegou o BARÃO.", 80, 4 if self.lado(k) == "nosso time" else 2
        if n == "HeraldKill":
            return f"{self.lado(k).capitalize()} pegou o Arauto.", 40
        if n == "HordeKill":
            return f"{self.lado(k).capitalize()} pegou as Larvas do Vazio.", 25
        if n in ("TurretKilled", "InhibKilled"):
            # De quem era a estrutura? 09/11: antes, se o nome não batia com o formato esperado, o código
            # assumia "o inimigo derrubou a nossa" e errava. Agora decide, por ordem de confiança:
            # 1) o TIME DE QUEM DERRUBOU (jogador, ou minion T100/T200); 2) o código T1/T2 no nome; 3) não sabe.
            e = ev.get("TurretKilled") or ev.get("InhibKilled") or ""
            inib = n == "InhibKilled"
            coisa = descrever_estrutura(e, inib)
            time_quem = self.time_de(k)
            dono = self._time_estrutura(e)
            # O ID da própria estrutura diz de qual time ela era. É mais confiável que o KillerName,
            # que pode ser minion/objeto ou chegar sem correspondência com a lista de jogadores.
            if dono and self.meu_time:
                nossa_vitoria = dono != self.meu_time
            elif time_quem and self.meu_time:
                nossa_vitoria = time_quem == self.meu_time
            else:
                return f"Uma estrutura foi destruída: {coisa}, mas o lado não foi confirmado; não narre.", 0, 1
            if nossa_vitoria:
                fui_eu = self._sou_eu(k)
                quem = "VOCÊ derrubou" if fui_eu else "Nosso time derrubou"
                return f"{quem} {coisa} do time inimigo.", (50 if inib else 35 if fui_eu else 30), (3 if inib or fui_eu else 2)
            return f"O time inimigo derrubou {coisa} do NOSSO time.", 55 if inib else 35, 1
        if n == "Ace":
            nosso = ev.get("AcingTeam", "") == self.meu_time
            return ("ACE do nosso time: o time inimigo inteiro morreu!" if nosso else "Levamos ACE: o nosso time inteiro morreu."), 70, 4 if nosso else 1
        if n == "GameEnd":
            self.terminou = "VITÓRIA" if ev.get("Result") == "Win" else "DERROTA"
            return f"FIM DE JOGO: {self.terminou}.", 100, 5 if self.terminou == "VITÓRIA" else 1
        return "", 0

    # ---------- textos para a IA ----------
    def _mm(self, t):
        return f"{int(t // 60)}:{int(t % 60):02d}"

    def resumo(self) -> str:
        if not self.dados:
            return "[JOGO fora de partida]"
        ap = self.dados.get("activePlayer", {})
        st = ap.get("championStats", {})
        s = self.eu.get("scores", {})
        vida = int(100 * st.get("currentHealth", 0) / max(st.get("maxHealth", 1), 1))
        if self.eu.get("isDead"):
            estado = f"MORTO (volta em {int(self.eu.get('respawnTimer', 0))} s)"
        elif time.time() < self.base_ate:
            estado = f"VIVO, NA BASE ({self.base_motivo}), vida {vida}%"
        else:
            estado = f"VIVO, vida {vida}%"
        placar = {"ORDER": 0, "CHAOS": 0}
        for p in self.dados.get("allPlayers", []):
            placar[p.get("team", "ORDER")] = placar.get(p.get("team", "ORDER"), 0) + p.get("scores", {}).get("kills", 0)
        nosso = placar.get(self.meu_time, 0)
        deles = sum(v for t, v in placar.items() if t != self.meu_time)
        return (f"[JOGO {self._mm(self.gt)} | jogador de {self.eu.get('championName', '?')} ({ROTA.get(self.eu.get('position', ''), '?')}): "
                f"{estado} | KDA {s.get('kills', 0)}/{s.get('deaths', 0)}/{s.get('assists', 0)} | farm {s.get('creepScore', 0)} | "
                f"ouro {int(ap.get('currentGold', 0))} | nível {ap.get('level', '?')} | placar {nosso} x {deles}]")

    def ficha(self) -> str:
        """21/11: contexto COMPARTILHADO e curto para a Rita e o Gomes (o Gomes antes só recebia o resumo, sem itens nem
        inimigos, e por isso chutava build). Atualização do jogo + itens reais de todo mundo."""
        if not self.dados:
            return "[PARTIDA] fora de partida agora."
        try:
            import conhecimento_lol
            versao = conhecimento_lol.versao_atual() or "?"
        except Exception:
            versao = "?"
        meus = ", ".join(i.get("displayName", "") for i in self.eu.get("items", []) if not i.get("consumable")) or "nenhum"
        lados = []
        for titulo, mesmo in (("Inimigos", False), ("Aliados", True)):
            gente = []
            for q in self.dados.get("allPlayers", []):
                if q is self.eu or (q.get("team") == self.meu_time) != mesmo:
                    continue
                sc = q.get("scores", {})
                it = ", ".join(i.get("displayName", "") for i in q.get("items", []) if not i.get("consumable")) or "sem itens"
                gente.append(f"{q.get('championName')} {ROTA.get(q.get('position', ''), '')} {sc.get('kills', 0)}/{sc.get('deaths', 0)}/"
                             f"{sc.get('assists', 0)} ({it})")
            lados.append(f"{titulo}: " + "; ".join(gente))
        return (f"[PARTIDA, dados oficiais da Riot, atualização {versao}] {self.resumo()} Itens do jogador: {meus}. "
                + (f"Runas: {self.runas}. " if self.runas else "") + " | ".join(lados))

    def completo(self) -> str:
        """Tudo o que a IA pode precisar para responder a uma pergunta (ferramenta estado_da_partida)."""
        if not self.dados:
            return "Fora de partida: não há dados do jogo agora."
        linhas = [self.resumo()]
        meus = [i.get("displayName", "") for i in self.eu.get("items", []) if not i.get("consumable")]
        linhas.append("Seus itens: " + (", ".join(meus) or "nenhum"))
        if self.runas:
            linhas.append(f"Suas runas: {self.runas}")
        for titulo, mesmo in (("INIMIGOS", False), ("ALIADOS", True)):
            gente = []
            for p in self.dados.get("allPlayers", []):
                if p is self.eu or (p.get("team") == self.meu_time) != mesmo:
                    continue
                sc = p.get("scores", {})
                k, d_ = sc.get("kills", 0), sc.get("deaths", 0)
                forca = "FORTE" if k - d_ >= 2 else "fraco" if d_ - k >= 2 else "normal"
                it = ", ".join(i.get("displayName", "") for i in p.get("items", []) if not i.get("consumable")) or "sem itens"
                morto = f", MORTO por {int(p.get('respawnTimer', 0))} s" if p.get("isDead") else ""
                gente.append(f"{p.get('championName')} ({ROTA.get(p.get('position', ''), '?')}) {k}/{d_}/{sc.get('assists', 0)} "
                             f"nv{p.get('level', '?')} [{forca}{morto}] itens: {it}")
            linhas.append(f"{titulo}: " + " | ".join(gente))
        obj = [f"{n} em {int(t - self.gt)} s" if t > self.gt else f"{n} disponível" for n, t in self.proximo.items()]
        linhas.append("Objetivos: " + ", ".join(obj))
        if self.linha:
            linhas.append("Últimos acontecimentos (os ÚNICOS que aconteceram; não invente outros): "
                          + " | ".join(f"há {int(self.gt - t)} s: {txt}" for t, txt in list(self.linha)[-8:]))
        inimigos = [p for p in self.dados.get("allPlayers", []) if p.get("team") != self.meu_time]
        compra = loja.sugestoes(self.eu.get("championName", ""), self.eu.get("items", []),
                                self.dados.get("activePlayer", {}).get("currentGold", 0), inimigos)
        if compra:
            linhas.append(compra)
        return "\n".join(linhas)

    def retrato(self) -> str:
        """Foto da partida SEM interpretar eventos (09/11, modo conversa): só campos que a Riot já dá prontos —
        campeões, itens, ouro, nível, KDA, quem está morto agora — e a loja real. Nada de torres/dragões/narração."""
        if not self.dados:
            return "Fora de partida: não há dados do jogo agora."
        a = self.dados.get("activePlayer", {})
        eu = self.eu or {}
        sc = eu.get("scores", {})
        meus = [i.get("displayName", "") for i in eu.get("items", []) if not i.get("consumable")]
        linhas = [f"Tempo de jogo {self._mm(self.gt)}. O jogador joga de {eu.get('championName', '?')} "
                  f"({ROTA.get(eu.get('position', ''), '?')}), nível {a.get('level', '?')}, "
                  f"KDA {sc.get('kills', 0)}/{sc.get('deaths', 0)}/{sc.get('assists', 0)}, "
                  f"farm {sc.get('creepScore', 0)}, ouro agora {int(a.get('currentGold', 0))}.",
                  "Itens dele: " + (", ".join(meus) or "nenhum")]
        if self.runas:
            linhas.append(f"Runas dele: {self.runas}")
        for titulo, mesmo in (("INIMIGOS", False), ("ALIADOS", True)):
            gente = []
            for p in self.dados.get("allPlayers", []):
                if p is self.eu or (p.get("team") == self.meu_time) != mesmo:
                    continue
                c = p.get("scores", {})
                it = ", ".join(i.get("displayName", "") for i in p.get("items", []) if not i.get("consumable")) or "sem itens"
                gente.append(f"{p.get('championName')} ({ROTA.get(p.get('position', ''), '?')}) "
                             f"{c.get('kills', 0)}/{c.get('deaths', 0)}/{c.get('assists', 0)} nv{p.get('level', '?')} itens: {it}")
            linhas.append(f"{titulo}: " + " | ".join(gente))
        inimigos = [p for p in self.dados.get("allPlayers", []) if p.get("team") != self.meu_time]
        compra = loja.sugestoes(eu.get("championName", ""), eu.get("items", []), a.get("currentGold", 0), inimigos)
        if compra:
            linhas.append(compra)
        return "\n".join(linhas)

    def inimigos_mortos(self) -> list:
        return [(p.get("championName"), int(p.get("respawnTimer", 0))) for p in (self.dados or {}).get("allPlayers", [])
                if self.meu_time and p.get("team") != self.meu_time and p.get("isDead") and p.get("respawnTimer", 0) >= 15]
