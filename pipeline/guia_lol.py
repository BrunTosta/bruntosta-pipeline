"""guia_lol.py — guia de campeão para a Rita (macro) e o Gomes (micro) (02/12).

Fonte: base aberta "awesome-league-of-legends" (Sorena AI, licença Apache 2.0), clonada em
recursos/estudo_sensii/awesome-league-of-legends. Builds e counters vêm do U.GG (Esmeralda+, patch na [meta] de cada
arquivo); guia, combos e playbook são texto curado (v1). Os textos estão em inglês: a Rita e o Gomes traduzem ao falar.

Regra da Riot (política de apps de terceiros): isto é conhecimento de ANTES da partida (como jogar o campeão, matchup,
plano por fase). Nada aqui conta recarga do inimigo nem avisa "power spike dele agora".

Teste: .venv\\Scripts\\python.exe -X utf8 guia_lol.py Veigar MIDDLE Malzahar
"""
import os
import re
import sys
import tomllib
from functools import lru_cache
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BASE = Path(os.environ.get("GUIA_LOL_BASE", AQUI / "recursos" / "estudo_sensii" / "awesome-league-of-legends"))

# posição da API do cliente (allPlayers[].position) -> pasta da base
ROTA = {"TOP": "top", "JUNGLE": "jungle", "MIDDLE": "mid", "MID": "mid", "BOTTOM": "adc", "BOT": "adc",
        "UTILITY": "support", "SUPPORT": "support"}
FASE_PLAYBOOK = {"laning": "0", "early": "1", "mid": "2", "late": "3"}
ROTA_PLAYBOOK = {"top": "2.0", "jungle": "2.1", "mid": "2.2", "adc": "2.3", "support": "2.4"}
APELIDO = {"wukong": "monkeyking", "nunuwillump": "nunu", "renataglasc": "renata"}


def disponivel() -> bool:
    return (BASE / "champion-guide").is_dir()


def slug(campeao: str) -> str:
    s = re.sub(r"[^a-z0-9]", "", (campeao or "").lower())
    return APELIDO.get(s, s)


def rota(posicao: str) -> str:
    p = (posicao or "").strip().upper()
    return ROTA.get(p, p.lower() if p.lower() in ROTA_PLAYBOOK else "")


@lru_cache(maxsize=512)
def _ler(caminho: str):
    try:
        with open(caminho, "rb") as f:
            return tomllib.load(f)
    except Exception:
        return None


def _arq(pasta, campeao, tipo, funcao):
    s = slug(campeao)
    base = BASE / pasta / s
    if funcao:
        alvo = base / f"{s}-{tipo}-{funcao}.toml"
        if alvo.exists():
            return _ler(str(alvo))
    for arq in sorted(base.glob(f"{s}-{tipo}-*.toml")):   # sem a rota pedida: a primeira que existir
        return _ler(str(arq))
    return None


def _corta(t, n):
    t = re.sub(r"\s+", " ", t or "").strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


def _nomes(itens):
    return ", ".join(i.get("name", "?") for i in itens or [])


def build(campeao, funcao="") -> str:
    d = _arq("champion-builds", campeao, "build", funcao)
    if not d:
        return ""
    m, it = d.get("meta", {}), d.get("items", {})
    partes = [f"build {m.get('role', '')} (U.GG Esmeralda+, patch {m.get('patch', '?')}, "
              f"win rate {d.get('summary', {}).get('win_rate', '?')}%)"]
    if it.get("starting"):
        partes.append("início: " + _nomes(it["starting"].get("items")))
    if it.get("core"):
        partes.append("núcleo: " + _nomes(it["core"].get("items")))
    ru = d.get("runes", {})
    if ru.get("keystone"):
        partes.append(f"runa principal {ru['keystone'].get('name')}")
    sk = d.get("skills", {}).get("priority")
    if sk:
        partes.append("prioridade de skill " + " > ".join(sk))
    return "; ".join(partes)


def combos(campeao, n=3) -> str:
    d = _ler(str(BASE / "champion-combos" / f"{slug(campeao)}.toml"))
    if not d:
        return ""
    cs = sorted(d.get("combos", []), key=lambda c: {"Easy": 0, "Average": 1}.get(c.get("difficulty"), 2))
    return " | ".join(_corta(c.get("description"), 110) for c in cs[:n])


def matchup(campeao, funcao, oponente) -> str:
    d = _arq("champion-counters", campeao, "counters", funcao)
    if not d:
        return ""
    ms = d.get("matchups", [])
    if oponente:
        for m in ms:
            if slug(m.get("opponent")) == slug(oponente):
                return (f"contra {m['opponent']}: win rate {m.get('win_rate')}% em {m.get('matches')} partidas "
                        f"(confiança {m.get('confidence', '?')}), ouro aos 15 min {m.get('gold_adv_15', 0):+}")
    piores = sorted(ms, key=lambda m: m.get("win_rate", 50))[:3]
    if not piores:
        return ""
    txt = "matchups mais difíceis: " + ", ".join(f"{m['opponent']} ({m.get('win_rate')}%)" for m in piores)
    return (f"sem dado contra {oponente}; " + txt) if oponente else txt


def guia(campeao, funcao="") -> dict:
    return _arq("champion-guide", campeao, "guide", funcao) or {}


def plano_fase(campeao, funcao, fase) -> str:
    """fase: early | mid | late. Plano do campeão + manual da rota naquela fase."""
    g = guia(campeao, funcao)
    plano = g.get("game_plan", {}).get(fase, {})
    partes = []
    if plano:
        partes.append(f"{campeao} no {fase} game é '{plano.get('rating', '?')}': {_corta(plano.get('text'), 420)}")
    pb = playbook(funcao, fase)
    if pb:
        partes.append(f"manual da rota ({fase}): {_corta(pb, 420)}")
    return " ".join(partes)


def playbook(funcao, fase) -> str:
    pre = ROTA_PLAYBOOK.get(funcao)
    if not pre:
        return ""
    for arq in (BASE / "playbook").glob(f"{pre}.{FASE_PLAYBOOK.get(fase, '0')}-*.toml"):
        d = _ler(str(arq))
        if d:
            return d.get("content", {}).get("text", "")
    return ""


def para_gomes(campeao, posicao, oponente="") -> str:
    """Micro: build, combos e a matchup da rota."""
    f = rota(posicao)
    partes = [x for x in (build(campeao, f), "combos: " + combos(campeao) if combos(campeao) else "",
                          matchup(campeao, f, oponente)) if x]
    if not partes:
        return ""
    return (f"[GUIA DO CAMPEÃO, base aberta, em inglês: traduza ao falar] {campeao}"
            f"{' (' + f + ')' if f else ''}: " + " || ".join(partes)
            + ". Use para ENSINAR quando fizer sentido; não leia isto de uma vez nem fale a fonte.")


def para_rita(campeao, posicao) -> str:
    """Macro: forças, fraquezas e o plano da fase inicial."""
    f = rota(posicao)
    g = guia(campeao, f)
    ov = g.get("overview", {})
    partes = []
    if ov:
        partes.append("forças: " + _corta(ov.get("strengths"), 260))
        partes.append("fraquezas: " + _corta(ov.get("weaknesses"), 260))
    pl = plano_fase(campeao, f, "early")
    if pl:
        partes.append(pl)
    if not partes:
        return ""
    return (f"[GUIA DO CAMPEÃO, base aberta, em inglês: traduza ao falar] {campeao}"
            f"{' (' + f + ')' if f else ''}: " + " || ".join(partes)
            + ". Use para ENSINAR o plano de jogo quando fizer sentido; não leia isto de uma vez nem fale a fonte.")


def consulta(campeao, funcao="", oponente="") -> str:
    """Ferramenta guia_campeao: qualquer campeão (o do jogador, um inimigo, um aliado)."""
    f = rota(funcao) or (funcao or "").lower()
    if not (guia(campeao, f) or build(campeao, f)):
        return f"Sem guia para {campeao} na base. Use princípios gerais e diga que não tem o dado."
    g = guia(campeao, f)
    ov = g.get("overview", {})
    partes = [build(campeao, f), "combos: " + combos(campeao), matchup(campeao, f, oponente)]
    if ov:
        partes += ["forças: " + _corta(ov.get("strengths"), 220), "fraquezas: " + _corta(ov.get("weaknesses"), 220)]
    return f"{campeao} ({g.get('meta', {}).get('role', f) or '?'}), em inglês, traduza: " + " || ".join(p for p in partes if p)


def oponente_da_rota(dados, eu) -> str:
    """Inimigo na mesma posição do jogador (API do cliente)."""
    pos, time_ = (eu or {}).get("position", ""), (eu or {}).get("team", "")
    if not pos:
        return ""
    for p in (dados or {}).get("allPlayers", []):
        if p.get("team") != time_ and p.get("position") == pos:
            return p.get("championName", "")
    return ""


if __name__ == "__main__":
    c, pos, op = (sys.argv[1:] + ["Veigar", "MIDDLE", "Malzahar"][len(sys.argv[1:]):])[:3]
    print("base:", BASE, "ok" if disponivel() else "NÃO ENCONTRADA")
    print("\nGOMES:", para_gomes(c, pos, op))
    print("\nRITA:", para_rita(c, pos))
    print("\nFASE mid:", plano_fase(c, rota(pos), "mid"))
    print("\nCONSULTA Malzahar:", consulta("Malzahar", "mid", c))
    print("\nWukong:", bool(guia("Wukong")), "| Dr. Mundo:", bool(guia("Dr. Mundo")), "| Kai'Sa:", bool(guia("Kai'Sa")))
