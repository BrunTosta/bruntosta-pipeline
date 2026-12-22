r"""Fatos oficiais da partida (Riot match-v5) para os agentes e a checagem automática dos textos (21/11).

Criado depois de achar "quadra kill" em títulos/descrições da MF 19/11 quando a Riot registra só TRIPLE kill
(Vayne + Nocturne + Nautilus; a 4.ª kill da luta foi de um aliado). Regra: texto só afirma multikill que a Riot tem.

Uso: .venv\Scripts\python.exe scripts\fatos_riot.py trabalho/<proj>/riot_jN.json
"""
import json
import re
import sys
from pathlib import Path

NIVEIS = {"double": 2, "duplo": 2, "triple": 3, "tripla": 3, "triplo": 3, "quadra": 4, "penta": 5}


def carregar(riot):
    return json.loads(Path(riot).read_text(encoding="utf-8")) if not isinstance(riot, dict) else riot


def maior_multikill(r):
    mk = r.get("multikills") or {}
    for nome, n in (("penta", 5), ("quadra", 4), ("triple", 3), ("double", 2)):
        if mk.get(nome, 0) > 0:
            return n
    return 1 if r.get("kda", "0/").split("/")[0] != "0" else 0


def fatos(riot):
    r = carregar(riot)
    mk = r.get("multikills") or {}
    seq = [f"{int(k['t']) // 60}:{int(k['t']) % 60:02d} kill em {k['vitima']}" for k in r.get("kills", []) if "vitima" in k]
    return {"campeao": r.get("campeao"), "resultado": "vitória" if r.get("vitoria") else "derrota", "kda": r.get("kda"),
            "dano_campeoes": r.get("dano_campeoes"), "farm": r.get("farm"), "duracao": f"{r.get('duracao_s', 0) // 60} min",
            "multikills_oficiais": mk, "maior_multikill": maior_multikill(r), "kills_do_jogador": seq,
            "aviso": "Multikill só se estiver em multikills_oficiais. Ex.: 4 kills na mesma luta com uma kill de aliado no meio NÃO é quadra kill."}


def checar_texto(texto, riot):
    """Lista de problemas: multikill citado acima do que a Riot registrou."""
    r = carregar(riot)
    maior = maior_multikill(r)
    probs = []
    for m in re.finditer(r"\b(double|duplo|triple|tripla|triplo|quadra|penta)\s*-?\s*kill", texto, re.I):
        n = NIVEIS[m.group(1).lower()]
        depois = texto[m.end():m.end() + 12]
        if re.match(r"\s*(isso|mesmo|ou|\w{0,6})?\s*\?", depois):
            continue  # pergunta ("foi quadra kill isso?") não é afirmação
        if n > maior:
            probs.append(f"'{m.group(0)}' mas a Riot registra no máximo {['', 'kill', 'double', 'triple', 'quadra', 'penta'][maior]} kill")
    # 21/11: o Codex escreveu "teve first blood" numa partida em que o first blood não foi do Bruno
    if re.search(r"\bfirst\s*blood\b", texto, re.I) and not r.get("first_blood"):
        probs.append("texto fala em first blood, mas a Riot registra que o first blood não foi do jogador")
    if re.search(r"\b(vit[óo]ria|ganhamos|venci)\b", texto, re.I) and not r.get("vitoria"):
        probs.append("texto fala em vitória, mas a Riot registra derrota")
    return sorted(set(probs))


if __name__ == "__main__":
    print(json.dumps(fatos(sys.argv[1]), ensure_ascii=False, indent=1))
