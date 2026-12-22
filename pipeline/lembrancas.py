"""lembrancas.py — a Rita e o Gomes lembram das 3 últimas partidas (21/11, pedido do Bruno).

Peso: ~60 tokens por partida (~200 no total), enviados UMA vez quando a sessão conecta (instrução de sistema).
Não muda a latência das respostas. Desliga com:  setx COACH_LIVE_LEMBRANCAS 0

De onde vem (só dado real):
  - no fim de cada partida, o próprio coach grava o placar final que a API do jogo mostrou (KDA, farm, quem mais matou
    o Bruno, resultado) → trabalho/coach_lol/partidas_recentes.json (guarda só as 3 últimas);
  - na primeira vez, sem arquivo, semeia com os riot_jN.json mais recentes do pipeline (dados oficiais da Riot).
Regra no prompt: usar no máximo 1 lembrança a cada ~10 min, só quando combina com o momento (mesmo campeão, mesmo
adversário, morte parecida), sem inventar detalhe que não está na lista e sem humilhar.
"""
import json
import os
from collections import Counter
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ARQ = AQUI / "trabalho" / "coach_lol" / "partidas_recentes.json"
LIGADO = os.environ.get("COACH_LIVE_LEMBRANCAS", "1") == "1"
MAX = 3


def _ler():
    try:
        return json.loads(ARQ.read_text(encoding="utf-8"))
    except Exception:
        return None


def _gravar(lista):
    ARQ.parent.mkdir(parents=True, exist_ok=True)
    tmp = ARQ.with_suffix(".tmp")
    tmp.write_text(json.dumps(lista[-MAX:], ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(ARQ)


def salvar(reg):
    lista = [r for r in (_ler() or []) if r.get("id") != reg.get("id")]
    lista.append(reg)
    lista.sort(key=lambda r: r.get("quando", ""))
    _gravar(lista)


def registro_da_api(p):
    """Placar final pela API ao vivo (objeto Partida com dados ainda presentes)."""
    eu = p.eu or {}
    sc = eu.get("scores", {})
    me = p.meu_nick
    mortes = Counter()
    for ev in (p.dados or {}).get("events", {}).get("Events", []):
        if ev.get("EventName") == "ChampionKill" and p._jogador(ev.get("VictimName")) is eu:
            k = p._jogador(ev.get("KillerName"))
            mortes[k.get("championName") if k else "torre/minion/monstro"] += 1
    return {"id": f"api:{datetime.now():%Y%m%d%H%M}", "quando": datetime.now().isoformat(timespec="minutes"),
            "fonte": "API do jogo (placar final)", "campeao": eu.get("championName", "?"), "rota": eu.get("position") or "",
            "resultado": {"VITÓRIA": "vitória", "DERROTA": "derrota"}.get(p.terminou or "", "saiu antes do fim"),
            "kda": f"{sc.get('kills', 0)}/{sc.get('deaths', 0)}/{sc.get('assists', 0)}", "farm": sc.get("creepScore", 0),
            "minutos": int(p.gt // 60), "mais_matou": mortes.most_common(1)[0] if mortes else None, "me": me}


def registro_do_riot(arq):
    r = json.loads(Path(arq).read_text(encoding="utf-8"))
    mortes = Counter(m.get("assassino", "?") for m in r.get("mortes", []))
    mk = {k: v for k, v in (r.get("multikills") or {}).items() if v}
    return {"id": r["match_id"], "quando": r.get("inicio", "")[:16], "fonte": "Riot (match-v5)", "campeao": r["campeao"],
            "rota": r.get("rota", ""), "resultado": "vitória" if r.get("vitoria") else "derrota", "kda": r.get("kda"),
            "farm": r.get("farm"), "minutos": int(r.get("duracao_s", 0) // 60), "adversario": r.get("adversario_rota"),
            "mais_matou": mortes.most_common(1)[0] if mortes else None, "multikills": mk}


def semear():
    """Sem arquivo ainda: as 3 partidas mais recentes que o pipeline já tem da Riot."""
    if _ler() is not None:
        return
    regs = []
    for f in (AQUI / "trabalho").glob("*/riot_j*.json"):
        try:
            regs.append(registro_do_riot(f))
        except Exception:
            pass
    regs.sort(key=lambda r: r.get("quando", ""))
    if regs:
        _gravar(regs[-MAX:])


def texto_para_prompt():
    if not LIGADO:
        return ""
    try:
        semear()
        lista = _ler() or []
    except Exception:
        return ""
    if not lista:
        return ""
    linhas = []
    for r in reversed(lista):
        d = r.get("quando", "")[:10]
        d = f"{d[8:10]}/{d[5:7]}" if len(d) == 10 else "?"
        x = f"- {d}: {r['campeao']} {r.get('rota', '')}".rstrip() + f", {r['resultado']}, KDA {r['kda']}, farm {r['farm']} em {r['minutos']} min"
        if r.get("adversario"):
            x += f", contra {r['adversario']} na rota"
        if r.get("mais_matou"):
            quem, n = r["mais_matou"]
            if n >= 2:
                x += f", quem mais matou o Bruno: {quem} ({n}x)"
        if r.get("multikills"):
            x += ", " + ", ".join(f"{v} {k} kill" for k, v in r["multikills"].items())
        linhas.append(x + f" [{r['fonte']}]")
    return ("\nLEMBRANÇAS DAS ÚLTIMAS PARTIDAS DO BRUNO (dados reais; a mais recente primeiro):\n" + "\n".join(linhas) +
            "\nComo usar: no máximo UMA lembrança a cada ~10 minutos, só quando combinar com o momento (mesmo campeão, "
            "mesmo adversário, morte parecida, farm parecido) — ex.: \"não vai morrer pra Aphelios de novo igual daquela "
            "vez, hein\". Só o que está nesta lista: não invente lance, minuto ou detalhe. Zoeira de amigo, sem humilhar. "
            "Nunca no meio de luta.\n")


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    t = texto_para_prompt()
    print(t, f"\n({len(t)} caracteres, ~{len(t) // 4} tokens)")
