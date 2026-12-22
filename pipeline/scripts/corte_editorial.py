"""Corte editorial (22/11, autonomia editorial do Bruno — DIRETRIZES B1b).

O mapa de ritmo (ritmo_dia.py mapa → ritmo_jN.json) diz a VELOCIDADE de cada trecho (fala 100%, silêncio em time lapse,
tela cinza cortada). Aqui o editor escolhe O QUE entra: janelas em hora do relógio, na ordem em que vão aparecer.
- Começo/fim de cada janela encaixam na frase (transcrição Whisper): nunca corta uma fala no meio.
- Dentro da janela vale o mapa (silêncio continua em time lapse); fora, corte.
- Replay em câmera lenta: {"replay": ["hh:mm:ss", "hh:mm:ss"], "vel": 50} entra onde estiver na lista (sem legenda,
  jogo mudo + trilha, como o time lapse).
Saída: trabalho/<proj>/ritmo_j<N>_editado.json (mesmo formato do mapa) — o longo_dia usa com "ritmo" no LONGO_CFG.

Uso (biblioteca): corte_editorial.construir(proj, jogo, "00:10:37", janelas, destino) → resumo
"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def seg_rel(h, g0):
    a, b, c = (float(x) for x in h.split(":"))   # 22/11: aceita fração de segundo ("00:34:23.3")
    x, y, z = (int(v) for v in g0.split(":"))
    return (a * 3600 + b * 60 + c) - (x * 3600 + y * 60 + z)


def _encaixar(a, b, falas, folga_fim=6.0):
    """a/b caindo no meio de uma frase → vai para o começo/fim dela (no máximo 6 s a mais no fim)."""
    for s in falas:
        if s["inicio"] < a < s["fim"]:
            a = s["inicio"] - 0.15
            break
    for s in falas:
        if s["inicio"] < b < s["fim"] and s["fim"] - b <= folga_fim:
            b = s["fim"] + 0.3
            break
    return a, b


def construir(proj, jogo, g0, janelas, destino=None):
    pasta = RAIZ / "trabalho" / proj
    m = json.loads((pasta / f"ritmo_j{jogo}.json").read_text(encoding="utf-8"))
    falas = [s for s in json.loads((pasta / "transcricao_medium.json").read_text(encoding="utf-8"))["segmentos"]
             if s["fim"] - s["inicio"] < 30]
    base = [s for s in m["segmentos"] if s["modo"] != "corte"]
    saida, resumo = [], []
    for j in janelas:
        if "replay" in j:
            a, b = (seg_rel(h, g0) for h in j["replay"])
            vel = int(j.get("vel", 50))
            saida.append({"modo": "replay", "a": a, "b": b, "vel": vel, "motivos": ["replay"], "ev": []})
            resumo.append((j["replay"][0], round((b - a) * 100 / vel, 1), "replay " + j.get("nota", "")))
            continue
        a, b = _encaixar(seg_rel(j["de"], g0), seg_rel(j["ate"], g0), falas)
        if j.get("fim_fixo"):                 # ex.: tela pós-jogo com lista de amigos logo depois — não esticar o fim
            b = seg_rel(j["ate"], g0)
        out = 0.0
        for s in base:
            x, y = max(a, s["a"]), min(b, s["b"])
            if y - x < 0.2:
                continue
            saida.append({**s, "a": round(x, 2), "b": round(y, 2), "motivos": s.get("motivos", []) + ["janela"]})
            out += (y - x) * 100 / s["vel"]
        resumo.append((j["de"], round(out, 1), j.get("nota", "")))
    r = {**m, "segmentos": saida, "editado": True, "janelas": janelas,
         "saida_s": round(sum((s["b"] - s["a"]) * 100 / s["vel"] for s in saida), 1)}
    destino = Path(destino or pasta / f"ritmo_j{jogo}_editado.json")
    destino.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    return r, resumo


def texto_da_janela(proj, g0, de, ate):
    """Para conferir o corte: as falas transcritas dentro da janela."""
    pasta = RAIZ / "trabalho" / proj
    falas = json.loads((pasta / "transcricao_medium.json").read_text(encoding="utf-8"))["segmentos"]
    a, b = seg_rel(de, g0), seg_rel(ate, g0)
    return [s["texto"] for s in falas if s["fim"] > a and s["inicio"] < b and s["fim"] - s["inicio"] < 30]
