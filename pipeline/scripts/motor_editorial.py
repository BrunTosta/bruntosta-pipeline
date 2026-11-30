"""Motor editorial (F5, 14/11/2026) — MODO ANÁLISE E RECOMENDAÇÃO. Entende o valor de cada cena em vez de só juntar kills.
NÃO corta, NÃO renderiza vídeo editado, NÃO publica e NÃO altera o pipeline principal. DESATIVADO por padrão (config\\motor_editorial.json: ligado=false);
a CLI só roda com --teste. Pesos e limiares são hipóteses iniciais a calibrar com a marcação do Bruno.

Para uma partida de uma gravação, o motor:
  1. lê SINAIS REAIS: Riot (kills, mortes, assistências, objetivos, placar de kills do time, ouro por minuto), transcrição (Whisper), microfone (voz),
     vídeo (tela preta, TAB, movimento) e áudio (mic mudo, estouro);
  2. cria CENAS candidatas (grupos de eventos + fala de reação + blocos de história) e as PONTUA com características explicáveis
     (envolvimento, stakes, tensão, swing de ouro, reação, humor/erro, novidade, narrativa) menos penalidades (TAB, tela preta, monotonia);
  3. dá a cada cena RELEVÂNCIA, CONFIANÇA (quantas fontes independentes concordam), PAPEL na narrativa e a RAZÃO de entrar ou sair;
  4. seleciona ~10 cenas (entra / talvez / sai) para o Bruno comparar com a avaliação dele antes de qualquer corte automático.
Nada é inventado: toda descrição vem de evento da Riot, de trecho da transcrição ou de medida de áudio/vídeo.

Uso: .venv\\Scripts\\python.exe scripts\\motor_editorial.py --teste analisar <projeto> [n_partida]
"""
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motor_detectores as D  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
TRAB = RAIZ / "trabalho"
CFG = RAIZ / "config" / "motor_editorial.json"
LEX = RAIZ / "config" / "motor_lexico.json"
MONSTRO_PT = {"BARON_NASHOR": "Barão Nashor", "ELDER_DRAGON": "Dragão Ancião", "RIFTHERALD": "Arauto", "HORDE": "Vastilarvas", "AIR_DRAGON": "Dragão do ar",
              "EARTH_DRAGON": "Dragão da terra", "FIRE_DRAGON": "Dragão do fogo", "WATER_DRAGON": "Dragão da água", "HEXTECH_DRAGON": "Dragão hextech",
              "CHEMTECH_DRAGON": "Dragão quimtech"}


def ligado():
    try:
        return bool(json.loads(CFG.read_text(encoding="utf-8")).get("ligado", False))
    except (OSError, ValueError):
        return False


def cfg():
    return json.loads(CFG.read_text(encoding="utf-8"))


def lexico():
    return json.loads(LEX.read_text(encoding="utf-8"))


def norm(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def achar_termos(texto, termos):
    """Termos do léxico presentes no texto (já normalizado), com fronteira de palavra; 'kkk' casa em 'kkkkk'."""
    n = " " + re.sub(r"[^a-z0-9 ]", " ", norm(texto)) + " "
    return sorted({t for t in termos if (" " + t + " " in n) or (t in ("kkk", "haha") and t in n)})


def kfmt(v):
    return f"{'+' if v >= 0 else '-'}{abs(v) / 1000:.1f}K".replace(".", ",")


def mmss(seg):
    seg = max(0, int(seg))
    return f"{seg // 60}:{seg % 60:02d}"


def hmmss(seg):
    seg = max(0, int(seg))
    return f"{seg // 3600}:{seg % 3600 // 60:02d}:{seg % 60:02d}"


# ------------------------------------------------------------------ contexto da partida
class Ctx:
    pass


def carregar(projeto, n=1, sinais=None):
    """Monta o contexto: Riot, offset gravação<->jogo, transcrição da janela e sinais (se já calculados)."""
    import short_v2
    pasta = TRAB / projeto
    c = Ctx()
    c.projeto, c.n, c.pasta = projeto, n, pasta
    c.riot = json.loads((pasta / f"riot_j{n}.json").read_text(encoding="utf-8"))
    c.extra = json.loads((pasta / f"riot_extra_j{n}.json").read_text(encoding="utf-8"))
    c.off = short_v2.offset_riot(pasta, c.riot)                      # gravação = jogo + off (calibrado pelas kills lidas no placar)
    c.dur_jogo = float(c.riot["duracao_s"])
    c.ini_rec, c.fim_rec = c.off, c.off + c.dur_jogo
    c.video = RAIZ / "entrada" / (projeto.replace("_", " ", 1) + ".mp4")      # '2026-11-10_23-42-43' -> 'entrada\2026-11-10 23-42-43.mp4'
    t = json.loads((pasta / "transcricao.json").read_text(encoding="utf-8"))["segmentos"]
    c.segs = [s for s in t if s["fim"] >= c.ini_rec and s["inicio"] <= c.fim_rec and not s.get("do_jogo")]
    c.momentos_antigos = json.loads((pasta / "momentos.json").read_text(encoding="utf-8")).get("momentos", [])
    ouro = c.extra["ouro_por_min"]
    c.ouro_t = np.array([o["min"] * 60 for o in ouro])
    c.ouro_d = np.array([o["diff"] for o in ouro], dtype=float)
    c.sinais = sinais
    c.lex = lexico()
    c.cfg = cfg()
    return c


def ouro_em(c, t_jogo):
    return float(np.interp(t_jogo, c.ouro_t, c.ouro_d))


def jogo(c, t_rec):
    return t_rec - c.off


# ------------------------------------------------------------------ eventos
def eventos(c):
    """Eventos da Riot em segundos de GRAVAÇÃO: {tipo, t, det}. Kills do time inteiro vêm do placar (riot_extra)."""
    ev = []
    b = c.riot
    t_bruno = []
    for k in b["kills"]:
        if "vitima" in k:
            ev.append({"tipo": "kill_bruno", "t": c.off + k["t"], "det": k})
            t_bruno.append(k["t"])
        elif k.get("especial") == "KILL_MULTI":
            ev.append({"tipo": "multikill", "t": c.off + k["t"], "det": k})
    for m in b["mortes"]:
        ev.append({"tipo": "morte_bruno", "t": c.off + m["t"], "det": m})
        t_bruno.append(m["t"])
    for a in b["assists"]:
        ev.append({"tipo": "assist_bruno", "t": c.off + a["t"], "det": a})
        t_bruno.append(a["t"])
    for p in c.extra["placar_kills"]:
        if not any(abs(p["t"] - x) < 1.5 for x in t_bruno):
            ev.append({"tipo": "kill_time", "t": c.off + p["t"], "det": p})
    for e in b["estruturas"]:
        ev.append({"tipo": "estrutura", "t": c.off + e["t"], "det": e})
    for m in b["monstros"]:
        ev.append({"tipo": "monstro", "t": c.off + m["t"], "det": m})
    return sorted(ev, key=lambda e: e["t"])


def agrupar(ev, lacuna):
    grupos, atual = [], []
    for e in ev:
        if atual and e["t"] - atual[-1]["t"] > lacuna:
            grupos.append(atual)
            atual = []
        atual.append(e)
    if atual:
        grupos.append(atual)
    return grupos


def primeiros(ev):
    """Eventos 'primeiros' da partida (primeira kill, primeira torre, primeiro inibidor, primeiro de cada monstro): ids de eventos."""
    vistos, ids = set(), set()
    for i, e in enumerate(ev):
        d = e["det"]
        chave = {"estrutura": d.get("tipo"), "monstro": d.get("monstro")}.get(e["tipo"], "kill" if e["tipo"] in ("kill_bruno", "kill_time", "morte_bruno") else None)
        if chave and chave not in vistos:
            vistos.add(chave)
            ids.add(i)
    return ids


# ------------------------------------------------------------------ sinais por cena
def falas_em(c, ini, fim):
    return [s for s in c.segs if s["fim"] >= ini and s["inicio"] <= fim]


def voz_em_cena(c, ini, fim):
    """(pico dB acima da mediana da voz, segundos de voz) em [ini, fim] a partir do microfone; (None, 0) se não há dado."""
    s = c.sinais
    if s is None or len(s["mic_db"]) == 0:
        return None, 0.0
    a, b = int((ini - s["t0"]) / 0.25), int((fim - s["t0"]) / 0.25)
    db, v = s["mic_db"][max(0, a):max(0, b)], s["voz"][max(0, a):max(0, b)]
    if len(db) == 0:
        return None, 0.0
    return float(db.max() - s["voz_mediana"]), float(v.sum() * 0.25)


def mov_em(c, ini, fim):
    s = c.sinais
    if s is None:
        return None
    a, b = int((ini - s["t0"]) / 0.1), int((fim - s["t0"]) / 0.1)
    m = s["movimento"][max(0, a):max(1, b)]
    return float(m.mean()) if len(m) else None


# ------------------------------------------------------------------ cena
def criar_cena(c, grupo, pri_ids, todos_ev):
    m, d = c.cfg["margem_antes_s"], c.cfg["margem_depois_s"]
    ini, fim = grupo[0]["t"] - m, grupo[-1]["t"] + d
    # estende com a fala de reação que começa logo depois do último evento (pausas <= 2,5 s, até +20 s)
    ext = fim
    for s in sorted(c.segs, key=lambda x: x["inicio"]):
        if grupo[-1]["t"] - 1 <= s["inicio"] <= ext + 2.5 and s["fim"] - grupo[-1]["t"] <= 20:
            ext = max(ext, s["fim"] + 0.5)
    fim = ext
    return {"ini": max(c.ini_rec, ini), "fim": min(c.fim_rec, fim), "eventos": grupo, "tem_primeiro": any(todos_ev.index(e) in pri_ids for e in grupo)}


def calcular(c, cena, det):
    """Características 0-1, penalidades, score 0-100, fontes e razões (todas rastreáveis)."""
    P = c.cfg["pesos"]
    ini, fim = cena["ini"], cena["fim"]
    evs = cena["eventos"]
    tj0, tj1 = jogo(c, ini), jogo(c, fim)
    cont = lambda t: sum(1 for e in evs if e["tipo"] == t)
    kb, mb, ab, mk = cont("kill_bruno"), cont("morte_bruno"), cont("assist_bruno"), [e["det"]["multikill"] for e in evs if e["tipo"] == "multikill"]
    kt = len([p for p in c.extra["placar_kills"] if tj0 <= p["t"] <= tj1])
    f = {}
    f["envolvimento"] = min(1.0, (kb * 1.0 + ab * 0.4 + mb * 0.7 + sum((x - 1) * 1.5 for x in mk)) / 4)
    w_obj = 0.0
    for e in evs:
        if e["tipo"] == "estrutura":
            w_obj = max(w_obj, c.cfg["peso_estrutura"].get(e["det"]["tipo"], 0.4))
        elif e["tipo"] == "monstro":
            w_obj = max(w_obj, c.cfg["peso_monstro"].get(e["det"]["monstro"], c.cfg["peso_monstro"]["outro"]))
    fight = min(1.0, kt / 6)
    fase = min(1.0, max(0.0, tj0 / c.dur_jogo))
    f["stakes"] = min(1.0, max(w_obj, 0.6 * fight) * (0.8 + 0.4 * fase))
    equil = 1 - min(1.0, abs(ouro_em(c, tj0)) / 5000)
    f["tensao"] = fight * (0.5 + 0.5 * equil)
    f["swing"] = min(1.0, abs(ouro_em(c, tj1 + 90) - ouro_em(c, tj0 - 45)) / 3500)
    pico, seg_voz = voz_em_cena(c, ini, fim + 4)
    falas = falas_em(c, ini, fim + 4)
    texto = " ".join(s["texto"] for s in falas)
    exc, hum, pal = achar_termos(texto, c.lex["exclamacao"]), achar_termos(texto, c.lex["humor_erro"]), achar_termos(texto, c.lex["palavrao"])
    reacao_voz = 0.0 if pico is None else min(1.0, max(0.0, (pico - 6) / 18))
    f["reacao"] = max(reacao_voz, min(1.0, 0.35 * len(exc)))
    morte_exec = [e for e in evs if e["tipo"] == "morte_bruno" and (e["det"].get("assassino") in (None, "torre/monstro"))]
    ganancia = [m for m in evs if m["tipo"] == "morte_bruno" and any(k["tipo"] == "kill_bruno" and 0 < m["t"] - k["t"] <= 10 for k in evs)]
    f["humor"] = max(0.7 if hum else 0.0, 0.6 if morte_exec else 0.0, 0.5 if ganancia else 0.0)
    f["novidade"] = 1.0 if cena["tem_primeiro"] else 0.0
    tp, tfinal = c.extra["pior_momento"]["min"] * 60, c.extra["final"]["min"] * 60
    cruza = next((t for t, d in zip(c.ouro_t, c.ouro_d) if t > tp and d >= 0), tp + 300)
    virada = tp - 60 <= tj0 <= cruza + 120 and (ouro_em(c, cruza + 120) - ouro_em(c, tp)) >= 1500
    nexus = any(e["tipo"] == "estrutura" and e["det"]["tipo"] == "NEXUS_BUILDING" for e in evs)
    climax = fase >= 0.8 and f["stakes"] >= 0.55
    f["narrativa"] = 1.0 if (virada or climax or nexus) else 0.0
    pen = {}
    pen["placar_aberto"] = D.fracao_coberta(ini, fim, det["placar_aberto"]) * c.cfg["penalidades_max"]["placar_aberto"]
    pen["tela_preta"] = D.fracao_coberta(ini, fim, det["tela_preta"]) * c.cfg["penalidades_max"]["tela_preta"]
    pen["monotonia"] = D.fracao_coberta(ini, fim, det["monotonia"]) * c.cfg["penalidades_max"]["monotonia"]
    bruto = sum(P[k] * f[k] for k in P)
    score = max(0.0, min(100.0, bruto - sum(pen.values())))
    mv = mov_em(c, ini, fim)
    mov_med = float(np.median(c.sinais["movimento"])) if c.sinais is not None else None
    fontes = []
    if evs:
        fontes.append("riot")
    if reacao_voz >= 0.3 or seg_voz >= 3:
        fontes.append("voz(mic)")
    if falas:
        fontes.append("transcrição")
    if mv is not None and mov_med and mv >= 1.3 * mov_med:
        fontes.append("vídeo(movimento)")
    conf = "alta" if len(fontes) >= 3 else "média" if len(fontes) == 2 else "baixa"
    return {"features": {k: round(v, 2) for k, v in f.items()}, "penalidades": {k: round(v, 1) for k, v in pen.items()}, "score": round(score, 1),
            "fontes": fontes, "confianca": conf, "pico_voz_db": None if pico is None else round(pico, 1), "kills_time": kt, "kb": kb, "mb": mb, "ab": ab,
            "multikill": mk, "exclamacoes": exc, "humor_lexico": hum, "palavroes": pal, "morte_exec": bool(morte_exec), "ganancia": bool(ganancia),
            "virada": bool(virada), "climax": bool(climax), "nexus": bool(nexus), "w_obj": round(w_obj, 2), "fase": round(fase, 2)}


def relevancia(score, c):
    r = c.cfg["relevancia"]
    return "alta" if score >= r["alta_min"] else "média" if score >= r["media_min"] else "baixa"


def papel(c, cena, m, bloqueados=()):
    """Papel que a cena poderia ter na narrativa do vídeo (regras explicáveis, ordem = prioridade). 'bloqueados' = papéis únicos já ocupados."""
    f, tj = m["features"], jogo(c, cena["ini"])
    if m["nexus"] and "desfecho" not in bloqueados:
        return "desfecho"
    if m["virada"] and m["score"] >= c.cfg["relevancia"]["media_min"] and "virada" not in bloqueados:
        return "virada"
    if m["climax"] and "clímax" not in bloqueados:
        return "clímax"
    if f["humor"] >= 0.7 and f["stakes"] < 0.6:
        return "alívio cômico / erro engraçado"
    if m["multikill"] or (m["kb"] >= 2 and f["swing"] >= 0.3):
        return "jogada decisiva"
    if m["w_obj"] >= 0.5 and m["kills_time"] >= 2:
        return "tensão de objetivo"
    if m["w_obj"] >= 0.5:
        return "objetivo (resultado, sem luta)"
    if f["humor"] >= 0.5 and f["stakes"] < 0.9:
        return "alívio cômico / erro engraçado"
    if f["reacao"] >= 0.6:
        return "reação"
    if tj < 600:
        return "abertura / rotas"
    if m["kills_time"] >= 3:
        return "escalada (luta)"
    return "contexto"


def refinar_papeis(c, av, max_virada=2):
    """'Clímax' é UM só (o melhor da fase final), 'virada' até 'max_virada' (as de maior score); os demais recebem o papel seguinte da lista."""
    for nome, limite in (("clímax", 1), ("virada", max_virada), ("desfecho", 1)):
        ocupados = sorted([x for x in av if x["m"]["papel"] == nome], key=lambda x: -x["m"]["score"])
        for x in ocupados[limite:]:
            x["m"]["papel"] = papel(c, x["cena"], x["m"], bloqueados=(nome,))


def descrever(c, cena, m):
    ev = cena["eventos"]
    p = []
    if m["kb"] or m["mb"] or m["ab"] or m["multikill"]:
        vit = [e["det"]["vitima"] for e in ev if e["tipo"] == "kill_bruno"]
        bits = []
        if m["kb"]:
            bits.append(f"{m['kb']} kill" + ("s" if m["kb"] > 1 else "") + (f" ({', '.join(vit)})" if vit else ""))
        if m["multikill"]:
            bits.append("multikill de " + "/".join(str(x) for x in m["multikill"]))
        if m["ab"]:
            bits.append(f"{m['ab']} assistência" + ("s" if m["ab"] > 1 else ""))
        if m["mb"]:
            ass = [e["det"]["assassino"] for e in ev if e["tipo"] == "morte_bruno"]
            bits.append(f"{m['mb']} morte" + ("s" if m["mb"] > 1 else "") + f" (para {', '.join(ass)})")
        p.append("Bruno: " + ", ".join(bits))
    if m["kills_time"]:
        tj1 = jogo(c, cena["fim"])
        pl = [x for x in c.extra["placar_kills"] if x["t"] <= tj1]
        p.append(f"{m['kills_time']} kills de campeão na cena" + (f" (placar do jogo {pl[-1]['meu_time']}×{pl[-1]['inimigo']})" if pl else ""))
    for e in ev:
        d = e["det"]
        if e["tipo"] == "monstro":
            p.append(f"{MONSTRO_PT.get(d['monstro'], d['monstro'])} {'do nosso time' if d['nossa'] else 'do inimigo'}")
        elif e["tipo"] == "estrutura":
            nome, fem = ("inibidor", False) if d["tipo"].startswith("INHIB") else ("nexus", False) if d["tipo"].startswith("NEXUS") else ("torre", True)
            estado = ("perdida" if fem else "perdido") if d["perdemos"] else ("derrubada" if fem else "derrubado")
            p.append(f"{nome} {estado} ({d.get('rota', '').replace('_LANE', '').lower() or 'base'})")
    p.append(f"ouro do time {kfmt(ouro_em(c, jogo(c, cena['ini'])))}")
    falas = falas_em(c, cena["ini"], cena["fim"] + 4)
    if falas:
        t = " ".join(s["texto"] for s in falas)
        p.append("fala (Whisper): «" + " ".join(t.split()[:16]) + ("…" if len(t.split()) > 16 else "") + "»")
    return "; ".join(p)


def razao_entrar(c, cena, m):
    f, r = m["features"], []
    if f["envolvimento"] >= 0.4:
        r.append("envolvimento direto do Bruno")
    if f["stakes"] >= 0.5:
        r.append(f"o que está em jogo é alto (stakes {f['stakes']:.2f})" + (f", objetivo peso {m['w_obj']}" if m["w_obj"] else ""))
    if f["tensao"] >= 0.5:
        r.append("luta grande com jogo equilibrado (tensão)")
    if f["swing"] >= 0.4:
        r.append("mexe no ouro (swing ≥ 1,4K)")
    if m["pico_voz_db"] is not None and m["pico_voz_db"] >= 12:
        r.append(f"reação de voz forte (+{m['pico_voz_db']:.0f} dB sobre a voz normal)")
    if m["exclamacoes"]:
        r.append("exclamações na fala: " + ", ".join(m["exclamacoes"]))
    if m["humor_lexico"] or m["morte_exec"] or m["ganancia"]:
        r.append("tag: possível humor/erro, heurística de confiança baixa (" + ("léxico: " + ", ".join(m["humor_lexico"]) if m["humor_lexico"] else "morte para torre/monstro" if m["morte_exec"] else "morreu logo depois de uma kill") + ")")
    if f["novidade"]:
        r.append("contém um 'primeiro' da partida")
    if m["virada"]:
        r.append("faz parte da virada de ouro")
    return r


def razao_sair(c, cena, m):
    r = []
    if m["features"]["envolvimento"] < 0.2 and m["features"]["stakes"] < 0.3:
        r.append("baixo envolvimento e baixo stakes")
    for k, v in m["penalidades"].items():
        if v >= 3:
            r.append(f"penalidade de {k.replace('_', ' ')} ({v})")
    if m["features"]["reacao"] < 0.2:
        r.append("sem reação de voz")
    return r


def avaliar(c, cena, det):
    m = calcular(c, cena, det)
    m["relevancia"] = relevancia(m["score"], c)
    m["papel"] = papel(c, cena, m)
    m["descricao"] = descrever(c, cena, m)
    m["razoes_entrar"] = razao_entrar(c, cena, m)
    m["razoes_sair"] = razao_sair(c, cena, m)
    return m


# ------------------------------------------------------------------ blocos de fala e cortes
def cenas_de_historia(c, cenas, minimo=22.0):
    """Blocos contínuos de fala do Bruno (pausas <= 3 s) >= 'minimo' s fora de qualquer cena de evento: 'contexto / história'."""
    blocos, atual = [], None
    for s in sorted(c.segs, key=lambda x: x["inicio"]):
        if atual and s["inicio"] - atual[1] <= 3.0:
            atual[1] = s["fim"]
        else:
            if atual:
                blocos.append(atual)
            atual = [s["inicio"], s["fim"]]
    if atual:
        blocos.append(atual)
    saida = []
    for a, b in blocos:
        if b - a >= minimo and not any(D.sobrepoe((a, b), (x["ini"], x["fim"])) for x in cenas):
            saida.append({"ini": a, "fim": b, "eventos": [], "tem_primeiro": False, "historia": True})
    return saida


def cortes(c, det):
    """Candidatos a SAIR: maiores intervalos de monotonia, TAB, tela preta, silêncio e problemas de áudio dentro da partida."""
    out = []
    for tipo in ("monotonia", "placar_aberto", "tela_preta", "silencio", "audio"):
        for a, b, info in det.get(tipo, []):
            out.append({"tipo": tipo, "ini": a, "fim": b, "info": info})
    return out


# ------------------------------------------------------------------ seleção
def selecionar(c, avaliadas, cortes_, n_entra=6, n_talvez=1, n_sai=3, separacao=45.0):
    """~10 cenas para o Bruno marcar: entra (maiores scores com papéis variados), talvez (borda da relevância, fontes em desacordo) e sai (cortes reais)."""
    livre = lambda a, b, escolhidas: all(abs((a + b) / 2 - (x["ini"] + x["fim"]) / 2) >= separacao + (x["fim"] - x["ini"] + b - a) / 4 for x in escolhidas)
    escolhidas, vistos = [], set()
    ordem = sorted(avaliadas, key=lambda x: -x["m"]["score"])
    for x in ordem:                                              # 1.ª passada: um de cada papel
        if len([e for e in escolhidas if e["rotulo"] == "ENTRA"]) >= n_entra:
            break
        if x["m"]["relevancia"] == "alta" and x["m"]["papel"] not in vistos and livre(x["ini"], x["fim"], escolhidas):
            escolhidas.append(dict(x, rotulo="ENTRA"))
            vistos.add(x["m"]["papel"])
    for x in ordem:                                              # 2.ª passada: completa pelos maiores scores
        if len([e for e in escolhidas if e["rotulo"] == "ENTRA"]) >= n_entra:
            break
        if x["m"]["relevancia"] in ("alta", "média") and livre(x["ini"], x["fim"], escolhidas):
            escolhidas.append(dict(x, rotulo="ENTRA"))
    meio = [x for x in ordem if x["m"]["relevancia"] == "média" and livre(x["ini"], x["fim"], escolhidas)]
    meio.sort(key=lambda x: (x["m"]["confianca"] != "baixa", abs(x["m"]["score"] - 45)))
    for x in meio[:n_talvez]:
        escolhidas.append(dict(x, rotulo="TALVEZ"))
    for tipo in ("placar_aberto", "monotonia", "silencio", "tela_preta", "audio"):
        if len([e for e in escolhidas if e["rotulo"] == "SAI"]) >= n_sai:
            break
        cand = sorted([k for k in cortes_ if k["tipo"] == tipo and c.ini_rec < k["ini"] < c.fim_rec], key=lambda k: -(k["fim"] - k["ini"]))
        for k in cand:
            if livre(k["ini"], k["fim"], escolhidas):
                escolhidas.append({"ini": k["ini"], "fim": min(k["fim"], k["ini"] + 40), "rotulo": "SAI", "corte": k})
                break
    faltam = n_sai - len([e for e in escolhidas if e["rotulo"] == "SAI"])
    if faltam > 0:        # evento isolado sem consequência: cena com evento e score baixo
        baixos = sorted([x for x in avaliadas if x["m"]["relevancia"] == "baixa" and not x["cena"].get("historia") and x["cena"]["eventos"]],
                        key=lambda x: x["m"]["score"])
        for x in baixos:
            if faltam > 0 and livre(x["ini"], x["fim"], escolhidas):
                escolhidas.append(dict(x, rotulo="SAI"))
                faltam -= 1
    return sorted(escolhidas, key=lambda x: x["ini"])
