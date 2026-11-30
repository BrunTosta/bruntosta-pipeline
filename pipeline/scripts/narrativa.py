"""narrativa.py — FICHA DA HISTÓRIA de uma partida (21/11, experimento da etapa 3).

Lê só dado real: riot_jN.json + riot_extra_jN.json (Riot) e falas_log.json (o que a Rita/Gomes/Bruno disseram ao vivo).
Acha os "ganchos de história" que dá para contar sem inventar:
  - CONTRADIÇÃO: a IA disse uma coisa e a Riot diz outra (multikill maior que o real; "perdendo/ganhando X a Y" errado);
  - VIRADA: pior momento de ouro x final;
  - MAIOR LANCE: maior multikill confirmado pela Riot;
  - RESULTADO: vitória/derrota, KDA.
Cada gancho tem o segundo do jogo (g), o da gravação (t) e a fonte. A abertura e as "deixas" do vídeo saem DAQUI;
quem escreve as falas (Claude/Codex) só pode usar o que está na ficha, e o fatos_riot.py confere o texto.

Uso: .venv\\Scripts\\python.exe scripts\\narrativa.py <pasta_da_partida> <jogo>   → <pasta>/historia_jN.json
"""
import json
import re
import sys
from pathlib import Path

NUM = {"zero": 0, "um": 1, "uma": 1, "dois": 2, "duas": 2, "três": 3, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7,
       "oito": 8, "nove": 9, "dez": 10, "onze": 11, "doze": 12, "treze": 13, "catorze": 14, "quatorze": 14, "quinze": 15,
       "dezesseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19, "vinte": 20}
MULTI = {"double": 2, "triple": 3, "quadra": 4, "penta": 5}
QUEM = {"AI": "Rita", "GOMES": "Gomes", "Bruno": "Bruno"}


def n(x):
    return int(x) if x.isdigit() else NUM.get(x.lower())


def placar_em(extra, g):
    p = [k for k in extra["placar_kills"] if k["t"] <= g]
    return p[-1] if p else {"meu_time": 0, "inimigo": 0}


def ficha(pasta, jogo):
    pasta = Path(pasta)
    r = json.loads((pasta / f"riot_j{jogo}.json").read_text(encoding="utf-8"))
    ex = json.loads((pasta / f"riot_extra_j{jogo}.json").read_text(encoding="utf-8"))
    U = json.loads((pasta / "falas_log.json").read_text(encoding="utf-8"))
    off = [u["t"] - u["g"] for u in U if u.get("g")]
    off = sorted(off)[len(off) // 2] if off else r["inicio_jogo_na_gravacao_s"]
    multis = [(k["t"], k["multikill"]) for k in r["kills"] if k.get("especial") == "KILL_MULTI"]
    maior = max((m for _, m in multis), default=1)
    ganchos = [{"tipo": "resultado", "g": r["duracao_s"], "fonte": "Riot",
                "fato": f"{'Vitória' if r['vitoria'] else 'Derrota'} de {r['campeao']} {r['rota']}, KDA {r['kda']}, contra {r['adversario_rota']} na rota."}]
    if maior >= 2:
        g = max(t for t, m in multis if m == maior)
        ganchos.append({"tipo": "maior_lance", "g": g, "t": off + g, "fonte": "Riot",
                        "fato": f"Maior multikill confirmado pela Riot: {[k for k, v in MULTI.items() if v == maior][0]} kill."})
    vistos = set()
    for u in U:
        if u["s"] not in ("AI", "GOMES") or not u.get("g"):
            continue
        tx = u["x"]
        m = re.search(r"\b(double|triple|quadra|penta)\s*kill", tx, re.I)
        if m and MULTI[m.group(1).lower()] > maior and ("multi", m.group(1).lower()) not in vistos:
            vistos.add(("multi", m.group(1).lower()))
            ganchos.append({"tipo": "contradicao", "g": u["g"], "t": u["t"], "quem": QUEM[u["s"]], "fonte": "falas_log x Riot",
                            "disse": tx, "fato": f"{QUEM[u['s']]} falou em {m.group(1).lower()} kill; a Riot registra no máximo "
                                                 f"{[k for k, v in MULTI.items() if v == maior][0]} kill na partida."})
        m = re.search(r"(perdendo|ganhando|vencendo)\s+(?:por|de)\s+(\w+)\s+a\s+(\w+)", tx, re.I)
        if m and n(m.group(2)) is not None and n(m.group(3)) is not None and "placar" not in vistos:
            a, b = n(m.group(2)), n(m.group(3))
            p = placar_em(ex, u["g"])
            diz_perdendo = m.group(1).lower() == "perdendo"
            real_perdendo = p["meu_time"] < p["inimigo"]
            if diz_perdendo != real_perdendo:
                vistos.add("placar")
                ganchos.append({"tipo": "contradicao", "g": u["g"], "t": u["t"], "quem": QUEM[u["s"]], "fonte": "falas_log x Riot",
                                "disse": tx, "fato": f"{QUEM[u['s']]} disse que estávamos {m.group(1).lower()} de {a} a {b}; "
                                                     f"o placar real era {p['meu_time']} a {p['inimigo']} para o nosso time."})
    pior, fim = ex.get("pior_momento"), ex.get("final")
    if pior and fim and pior["diff"] < 0 < fim["diff"]:
        ganchos.append({"tipo": "virada", "g": pior["min"] * 60, "fonte": "Riot (ouro do time)",
                        "fato": f"No minuto {pior['min']:g} o time estava {-pior['diff']} de ouro atrás; terminou {fim['diff']} na frente."})
    return {"partida": r["match_id"], "campeao": r["campeao"], "offset_gravacao": off, "ganchos": ganchos}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    f = ficha(sys.argv[1], sys.argv[2])
    out = Path(sys.argv[1]) / f"historia_j{sys.argv[2]}.json"
    out.write_text(json.dumps(f, ensure_ascii=False, indent=1), encoding="utf-8")
    for g in f["ganchos"]:
        print(f"[{g['tipo']}] g={g['g']:.0f}s  {g['fato']}")
    print("→", out)
