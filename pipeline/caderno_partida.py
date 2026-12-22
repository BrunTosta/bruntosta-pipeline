"""08/12 (ideia do Bruno): caderno local da partida.

A API do próprio LoL (127.0.0.1:2999, lida pelo partida.py) é grátis. Em vez de mandar a ficha inteira para a Rita a
cada 20-45 s (era ~70% do que entrava no histórico dela), este caderno guarda a última "olhada" dela e, só quando ela
JÁ VAI FALAR, devolve UMA linha curta com o que mudou desde então + o momento do jogo (amassando, equilibrado,
morrendo demais). Não gera fala sozinho.
"""
import time


def _placar(d, meu_time):
    nosso = deles = 0
    for p in d.get("allPlayers", []):
        k = p.get("scores", {}).get("kills", 0)
        if p.get("team") == meu_time:
            nosso += k
        else:
            deles += k
    return nosso, deles


def _objetivos(partida):
    """Torres, dragões, arautos e barões de cada time, contados dos eventos oficiais."""
    conta = {"nosso": {"torre": 0, "dragão": 0, "barão": 0, "arauto": 0},
             "deles": {"torre": 0, "dragão": 0, "barão": 0, "arauto": 0}}
    tipos = {"TurretKilled": "torre", "DragonKill": "dragão", "BaronKill": "barão", "HeraldKill": "arauto"}
    for ev in (partida.dados or {}).get("events", {}).get("Events", []):
        t = tipos.get(ev.get("EventName"))
        if not t:
            continue
        try:
            lado = "nosso" if partida.time_de(ev.get("KillerName", "")) == partida.meu_time else "deles"
        except Exception:
            continue
        if t == "torre":    # torre: quem derruba é do time contrário ao dono; KillerName pode ser minion
            dono = ev.get("TurretKilled", "")
            if dono:
                lado = "deles" if (("T1" in dono) == (partida.meu_time == "ORDER")) else "nosso"
        conta[lado][t] += 1
    return conta


def foto(partida):
    """Números do momento (tudo local, nada vai para a IA aqui)."""
    d, eu = partida.dados, partida.eu or {}
    if not d:
        return None
    s = eu.get("scores", {})
    nosso, deles = _placar(d, partida.meu_time)
    return {"t": partida.gt, "k": s.get("kills", 0), "m": s.get("deaths", 0), "a": s.get("assists", 0),
            "farm": s.get("creepScore", 0), "nivel": d.get("activePlayer", {}).get("level", 0),
            "nosso": nosso, "deles": deles, "obj": _objetivos(partida)}


def _mm(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


def momento(f):
    """Rótulo pronto para ela não precisar calcular."""
    dif = f["nosso"] - f["deles"]
    obj_dif = sum(f["obj"]["nosso"].values()) - sum(f["obj"]["deles"].values())
    if f["m"] >= 3 and f["m"] >= f["k"] + 3:
        return "ele está MORRENDO DEMAIS (dá pra cobrar com carinho: menos morte, menos sofrimento)"
    if dif >= 6 or (dif >= 3 and obj_dif >= 2):
        return "o time dele está AMASSANDO"
    if dif <= -6 or (dif <= -3 and obj_dif <= -2):
        return "o time dele está ATRÁS, jogo pesado"
    if f["k"] >= 5 and f["k"] >= 2 * max(f["m"], 1):
        return "ele está FORTE na partida"
    return "jogo EQUILIBRADO"


class Caderno:
    def __init__(self):
        self.ultima = None       # foto da última vez que a Rita "olhou"
        self.ultima_em = 0.0
        self.partida_id = None

    def olhar(self, partida, minimo_s=60):
        """Devolve a linha para colar no recado que já vai para a Rita, ou "" se ela olhou há pouco ou nada mudou."""
        f = foto(partida)
        if not f:
            return ""
        pid = (partida.eu or {}).get("championName", ""), partida.meu_nick
        if pid != self.partida_id or (self.ultima and f["t"] < self.ultima["t"]):   # partida nova
            self.partida_id, self.ultima = pid, None
        agora = time.time()
        if self.ultima and agora - self.ultima_em < minimo_s:
            return ""
        a = self.ultima
        o = f["obj"]
        objs = " ".join(f"{n} {o['nosso'][n]}x{o['deles'][n]}" for n in ("torre", "dragão", "barão") if o["nosso"][n] or o["deles"][n])
        base = (f"{_mm(f['t'])}: ele {f['k']}/{f['m']}/{f['a']}, farm {f['farm']}, nível {f['nivel']}; "
                f"placar {f['nosso']}x{f['deles']}" + (f"; {objs}" if objs else ""))
        if a:
            mud = []
            for chave, nome in (("k", "kills"), ("m", "mortes"), ("a", "assist.")):
                if f[chave] - a[chave]:
                    mud.append(f"+{f[chave] - a[chave]} {nome}")
            pl = (f["nosso"] - a["nosso"], f["deles"] - a["deles"])
            if any(pl):
                mud.append(f"times +{pl[0]} x +{pl[1]}")
            for n in ("torre", "dragão", "barão"):
                dn, dd = o["nosso"][n] - a["obj"]["nosso"][n], o["deles"][n] - a["obj"]["deles"][n]
                if dn or dd:
                    mud.append(f"{n} +{dn} x +{dd}")
            if not mud:
                self.ultima_em = agora
                return ""
            desde = f"desde {_mm(a['t'])}: " + ", ".join(mud) + ". "
        else:
            desde = ""
        self.ultima, self.ultima_em = f, agora
        return (f"[CADERNO DA PARTIDA, dados oficiais; use se combinar com a fala, não leia] {desde}{base}. "
                f"Momento: {momento(f)}. "
                "Se citar KDA ou placar, use SÓ estes números: valem mais que qualquer número dito antes na conversa.")
