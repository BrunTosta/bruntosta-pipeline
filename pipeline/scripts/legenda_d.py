"""Legenda estilo D (Kinetic + HUD) — aprovada pelo Bruno em 21/11 como OPÇÃO LIGÁVEL (o padrão continua a legenda atual).

Vem da amostra scripts/experimentos/amostra_legendas_d_2026-11-21.py (35 s da MF, mediana 12 ms, 98% < 150 ms, +4% no render).
- 2–4 palavras por vez; a palavra entra quando é falada, destacada na cor de quem fala; as já ditas ficam brancas;
  as que ainda não foram ditas ocupam o lugar invisíveis (o texto não "pula").
- Quebra em pontuação, pausa, troca de falante; nunca termina em "o", "a", "da"…
- Etiqueta HUD do falante ("▸ RITA · IA AO VIVO"), acima da barra de habilidades e à esquerda da webcam.
- Efeitos contextuais SÓ com evento da Riot (kill, multikill, dragão/barão/arauto nosso), só em trecho a 100%,
  um de cada vez, longe do aviso do próprio jogo e dos cartões de runas/build. A borda vermelha de fala ("pressão") fica
  DESLIGADA: era sugestão e não foi aprovada.

Como ligar (reversível, nada muda sem isso):
  - longo: "legenda": "D" no arquivo do LONGO_CFG, ou  setx LEGENDA_ESTILO D  (volta com  setx LEGENDA_ESTILO atual).
  - Shorts: continuam com o Rift Pop (aprovado). O layout "V" daqui é só compatibilidade, não está ligado nos Shorts.
"""
import json
import os
import re
from pathlib import Path

COR = {"R": "&HA34FFF&", "G": "&H2E9AFF&", "B": "&H3DD2FF&"}
NOME = {"R": "RITA", "G": "GOMES", "B": "BRUNO"}
SUB = {"R": "IA AO VIVO", "G": "IA AO VIVO", "B": "AO VIVO"}
FRACAS = {"o", "a", "os", "as", "e", "de", "da", "do", "das", "dos", "com", "que", "no", "na", "em", "um", "uma", "pra", "por"}
LAY = {
    "H": dict(W=1920, H=1080, x=830, y=880, fs=84, tag_x=560, tag_y=748, tag_fs=27, slot=(390, 450), slot2=(390, 640), s=1.0),
    "V": dict(W=1080, H=1920, x=540, y=1112, fs=88, tag_x=270, tag_y=972, tag_fs=28, slot=(540, 790), slot2=(540, 790), s=0.9),
}
STYLE = "Style: D,Anton,60,&H00FFFFFF,&H000000FF,&H00140C1E,&H96000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1"
NOMES_OBJ = {"EARTH_DRAGON": "DRAGÃO DA MONTANHA", "WATER_DRAGON": "DRAGÃO DO OCEANO", "AIR_DRAGON": "DRAGÃO DAS NUVENS",
             "FIRE_DRAGON": "DRAGÃO INFERNAL", "HEXTECH_DRAGON": "DRAGÃO HEXTEC", "CHEMTECH_DRAGON": "DRAGÃO QUIMTEC",
             "ELDER_DRAGON": "DRAGÃO ANCIÃO", "BARON_NASHOR": "BARÃO", "RIFTHERALD": "ARAUTO"}


def ligado(cfg_valor=None):
    v = (cfg_valor or os.environ.get("LEGENDA_ESTILO", "atual")).strip().upper()
    return v == "D"


def ts(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def ev(layer, a, b, txt):
    return f"Dialogue: {layer},{ts(a)},{ts(b)},D,,0,0,0,,{txt}"


# ------------------------------------------------------------------ blocos de 2–4 palavras
def blocos(ws, max_pal=4, max_car=20, pausa=0.35):
    """ws = [{"a", "b", "q", "t"}] ordenadas, em tempo do vídeo final."""
    out, cur = [], []
    for w in ws:
        if cur:
            ult = cur[-1]
            txt = " ".join(x["t"] for x in cur + [w])
            if (w["q"] != ult["q"] or w["a"] - ult["b"] > pausa or len(cur) >= max_pal or len(txt) > max_car
                    or re.search(r"[.!?]$", ult["t"]) or (re.search(r",$", ult["t"]) and len(cur) >= 2)):
                out.append(cur)
                cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    for i in reversed(range(len(out) - 1)):          # palavra fraca no fim passa para o bloco seguinte
        while (len(out[i]) > 1 and out[i][-1]["t"].lower().strip(",") in FRACAS and out[i + 1][0]["q"] == out[i][-1]["q"]
               and out[i + 1][0]["a"] - out[i][-1]["b"] < 0.8 and len(out[i + 1]) < max_pal):
            out[i + 1].insert(0, out[i].pop())
    res = []
    for b in out:                                     # bloco de 1 palavra junta-se ao anterior se couber
        if (res and len(b) == 1 and res[-1][-1]["q"] == b[0]["q"] and b[0]["a"] - res[-1][-1]["b"] < pausa
                and len(" ".join(x["t"] for x in res[-1] + b)) <= max_car + 6 and len(res[-1]) < 5
                and not re.search(r"[.!?]$", res[-1][-1]["t"])):
            res[-1] += b
        else:
            res.append(b)
    return res


# ------------------------------------------------------------------ legenda + etiqueta
def etiqueta(q, a, b, L, entra=True):
    c = COR[q]
    w = int((len(NOME[q]) + len(SUB[q]) + 5) * L["tag_fs"] * 0.72 + 40)
    h = int(L["tag_fs"] * 1.5)
    x0, y0 = L["tag_x"], L["tag_y"]
    mv = f"\\move({x0 - 40},{y0},{x0},{y0},0,140)" if entra else f"\\pos({x0},{y0})"
    mt = f"\\move({x0 - 20},{y0 + h // 2},{x0 + 20},{y0 + h // 2},0,140)" if entra else f"\\pos({x0 + 20},{y0 + h // 2})"
    fad = "\\fad(120,120)" if entra else "\\fad(0,120)"
    return [ev(3, a, b, f"{{\\an7{mv}\\1c&H2A1610&\\1a&H20&\\bord0\\shad0{fad}\\p1}}m 0 0 l {w - 22} 0 l {w} 22 l {w} {h} l 0 {h}{{\\p0}}"),
            ev(4, a, b, f"{{\\an7{mv}\\1c{c}\\bord0\\shad0{fad}\\p1}}m 0 0 l 7 0 l 7 {h} l 0 {h}{{\\p0}}"),
            ev(4, a, b, f"{{\\an4{mt}\\fnBahnschrift\\b1\\fs{L['tag_fs']}\\c{c}\\bord0\\shad0\\fsp5{fad}}}▸ {NOME[q]}{{\\c&HBBBBBB&}} · {SUB[q]}")]


def legendas(ws, layout="H", fim_video=None):
    """Linhas Dialogue (estilo D) para as palavras ws. Retorna (linhas, blocos)."""
    L = LAY[layout]
    bls = blocos(ws)
    s, fim_ant = [], {}
    for k, bl in enumerate(bls):
        q = bl[0]["q"]
        c = COR.get(q, COR["R"])
        prox = bls[k + 1][0]["a"] if k + 1 < len(bls) else (fim_video or bl[-1]["b"] + 1.0)
        fim = min(bl[-1]["b"] + 0.35, prox - 0.02)
        pal = [w["t"].upper() for w in bl]
        depois_silencio = k == 0 or bls[k - 1][-1]["b"] < bl[0]["a"] - 0.5
        base = f"{{\\an2\\pos({L['x']},{L['y']})\\fnAnton\\fs{L['fs']}\\bord7\\3c&H140C1E&\\shad5\\4a&H40&\\fsp2}}"
        for i, w in enumerate(bl):
            a = w["a"]
            b = bl[i + 1]["a"] if i + 1 < len(bl) else fim
            if b <= a:
                continue
            partes = []
            for j, p in enumerate(pal):
                if j < i:
                    partes.append(f"{{\\c&HFFFFFF&\\alpha&H00&\\fscy100}}{p}")
                elif j == i:
                    partes.append(f"{{\\c{c}\\alpha&H00&\\fscy128\\t(0,110,\\fscy100)}}{p}")
                else:
                    partes.append(f"{{\\alpha&HFF&\\fscy100}}{p}")
            ini = base.replace("}", "\\fad(60,0)}", 1) if (i == 0 and depois_silencio) else base
            s.append(ev(5, a, b, ini + " ".join(partes)))
        cont = fim_ant.get(q) is not None and bl[0]["a"] - fim_ant[q] < 1.0 and k > 0 and bls[k - 1][0]["q"] == q
        s += etiqueta(q, bl[0]["a"], fim, L, entra=not cont)   # junto com a 1.ª palavra (sem quadro de etiqueta vazia)
        fim_ant[q] = fim
    return s, bls


# ------------------------------------------------------------------ efeitos contextuais (só dado da Riot)
def fx_kill(t, vitima, x, y, sc):
    r = int(46 * sc)
    mira = (f"m {-r} 0 b {-r} {-r * 0.55:.0f} {-r * 0.55:.0f} {-r} 0 {-r} b {r * 0.55:.0f} {-r} {r} {-r * 0.55:.0f} {r} 0 "
            f"b {r} {r * 0.55:.0f} {r * 0.55:.0f} {r} 0 {r} b {-r * 0.55:.0f} {r} {-r} {r * 0.55:.0f} {-r} 0 "
            f"m {-r + 9} 0 b {-r + 9} {r * 0.5:.0f} {-r * 0.5:.0f} {r - 9} 0 {r - 9} b {r * 0.5:.0f} {r - 9} {r - 9} {r * 0.5:.0f} {r - 9} 0 "
            f"b {r - 9} {-r * 0.5:.0f} {r * 0.5:.0f} {-r + 9} 0 {-r + 9} b {-r * 0.5:.0f} {-r + 9} {-r + 9} {-r * 0.5:.0f} {-r + 9} 0")
    cruz = (f"m -4 {-r - 14} l 4 {-r - 14} l 4 {-r + 16} l -4 {-r + 16} m -4 {r - 16} l 4 {r - 16} l 4 {r + 14} l -4 {r + 14} "
            f"m {-r - 14} -4 l {-r + 16} -4 l {-r + 16} 4 l {-r - 14} 4 m {r - 16} -4 l {r + 14} -4 l {r + 14} 4 l {r - 16} 4")
    a, b = t, t + 1.35
    return [ev(6, a, b, f"{{\\an7\\pos({x - int(150 * sc)},{y})\\1c&H3C3CFF&\\bord2\\3c&H140C1E&\\shad0\\fscx170\\fscy170"
                        f"\\t(0,130,\\fscx100\\fscy100)\\t(0,500,\\frz90)\\fad(0,220)\\p1}}{mira} {cruz}{{\\p0}}"),
            ev(6, a, b, f"{{\\an4\\pos({x - int(80 * sc)},{y - int(12 * sc)})\\fnAnton\\fs{int(70 * sc)}\\c&HFFFFFF&\\bord6\\3c&H140C1E&"
                        f"\\shad3\\fsp3\\fscx60\\t(0,120,\\fscx100)\\fad(0,220)}}KILL"),
            ev(6, a + 0.08, b, f"{{\\an4\\pos({x - int(78 * sc)},{y + int(34 * sc)})\\fnBahnschrift\\b1\\fs{int(28 * sc)}\\c&H3C3CFF&"
                               f"\\bord3\\3c&H140C1E&\\shad0\\fsp4\\fad(100,220)}}{vitima.upper()}")]


def fx_multikill(t, n, x, y, sc):
    nome = {2: "DOUBLE KILL", 3: "TRIPLE KILL", 4: "QUADRA KILL", 5: "PENTA KILL"}[n]
    a, b = t, t + 1.8
    fs = int(104 * sc)
    tre = "\\t(0,60,\\frz-3)\\t(60,120,\\frz3)\\t(120,180,\\frz-1)\\t(180,240,\\frz0)"
    return [ev(7, a, b, f"{{\\an5\\pos({x},{y + 10})\\fnAnton\\fs{fs}\\c&H3DD2FF&\\bord9\\3c&H140C1E&\\shad6\\4a&H30&\\fsp4"
                        f"\\fscx210\\fscy210\\t(0,140,\\fscx100\\fscy100){tre}\\fad(0,260)}}{nome}"),
            ev(6, a, a + 0.35, f"{{\\an5\\pos({x},{y + 10})\\fnAnton\\fs{fs}\\c&HFFFFFF&\\alpha&H60&\\bord0\\shad0\\blur8"
                               f"\\fscx100\\fscy100\\t(0,350,\\fscx190\\fscy190\\alpha&HFF&)}}{nome}"),
            ev(7, a + 0.15, b, f"{{\\an5\\pos({x},{y + int(76 * sc)})\\fnBahnschrift\\b1\\fs{int(26 * sc)}\\c&HDDDDDD&\\bord3"
                               f"\\3c&H140C1E&\\fsp6\\fad(120,260)}}CONFIRMADO PELA RIOT")]


def fx_objetivo(t, texto, x, y, sc, cor="&H3A7BC8&"):
    w, h = int(470 * sc), int(64 * sc)
    x0, y0 = x - w // 2, y - h // 2
    a, b = t, t + 2.4
    return [ev(6, a, b, f"{{\\an7\\move({x0},{y0 - 30},{x0},{y0},0,160)\\1c&H2A1610&\\1a&H18&\\bord0\\shad0\\fad(100,250)\\p1}}"
                        f"m 0 0 l {w - 22} 0 l {w} 22 l {w} {h} l 22 {h} l 0 {h - 22}{{\\p0}}"),
            ev(7, a, b, f"{{\\an7\\move({x0},{y0 - 30},{x0},{y0},0,160)\\1c{cor}\\bord0\\shad0\\fad(100,250)\\p1}}"
                        f"m 0 0 l 9 0 l 9 {h - 22} l 0 {h - 22}{{\\p0}}"),
            ev(7, a, b, f"{{\\an5\\move({x + 4},{y - 30},{x + 4},{y},0,160)\\fnBahnschrift\\b1\\fs{int(31 * sc)}\\c&HFFFFFF&\\bord0\\shad0"
                        f"\\fsp3\\fad(100,250)}}{{\\c{cor}}}▲{{\\c&HFFFFFF&}} {texto}")]


def efeitos_riot(riot, tr100, total, layout="H", ocupado=()):
    """riot = riot_jN.json (dict); tr100 = trechos a 100% [{a, b, out}] em tempo da gravação; ocupado = [(t0, t1)] em que os
    cartões grandes de runas/build (overlays_build) estão na tela → o efeito desce para o slot 2.
    Evento em corte ou em time lapse NÃO ganha efeito (o momento não está na tela a 100%). Retorna (linhas, log)."""
    L = LAY[layout]
    g0 = riot["inicio_jogo_na_gravacao_s"]

    def out(tj):
        r = g0 + tj
        s = next((s for s in tr100 if s["a"] <= r <= s["b"]), None)
        return None if s is None else s["out"] + r - s["a"]

    lista = []
    multi = {round(k["t"], 1): k["multikill"] for k in riot.get("kills", []) if k.get("especial") == "KILL_MULTI"}
    for k in riot.get("kills", []):
        if k.get("assassino") != riot.get("campeao") or k.get("especial") == "KILL_MULTI":
            continue
        t = out(k["t"])
        if t is None or not (0 <= t < total - 2):
            continue
        n = multi.get(round(k["t"], 1))
        if n and n in (2, 3, 4, 5):
            lista.append((t, "multi", n, f"{n}-kill (Riot)"))
        else:
            lista.append((t, "kill", k.get("vitima", ""), f"kill no {k.get('vitima', '?')} (Riot)"))
    for m in riot.get("monstros", []):
        t = out(m["t"])
        if t is not None and 0 <= t < total - 3 and m.get("nossa") and m.get("monstro") in NOMES_OBJ:
            lista.append((t, "obj", NOMES_OBJ[m["monstro"]] + " · NOSSO", f"{m['monstro']} nosso (Riot)"))
    lista.sort(key=lambda x: x[0])
    s, livre, log = [], -1.0, []
    dur = {"kill": 1.35, "multi": 1.8, "obj": 2.4}
    for t, tipo, arg, motivo in lista:
        t2 = max(t, livre + 0.1)
        if t2 - t > 1.5:                      # atrasaria demais: o momento já passou, melhor não mostrar
            log.append((round(t, 2), tipo, motivo + " — pulado (fila)"))
            continue
        x, y = L["slot2"] if any(a0 - 0.2 <= t2 <= a1 + 0.2 for a0, a1 in ocupado) else L["slot"]
        if tipo == "kill":
            s += fx_kill(t2, arg, x, y, L["s"])
        elif tipo == "multi":
            s += fx_multikill(t2, arg, x, y, L["s"])
        else:
            s += fx_objetivo(t2, arg, x, y, L["s"])
        livre = t2 + dur[tipo]
        log.append((round(t2, 2), tipo, motivo))
    return s, log


def ocupado_overlays(riot, tr, total):
    """Janelas dos cartões grandes do overlays_build (runas no início, build no fim), na mesma conta que ele usa."""
    import overlays_build as ob
    g0 = riot["inicio_jogo_na_gravacao_s"]
    res = []
    t_ini = ob.rec_para_out(tr, g0 + 20)
    if t_ini is not None:
        res.append((max(t_ini, 12.0), max(t_ini, 12.0) + 7.0))
    t_fim = ob.rec_para_out(tr, g0 + riot.get("duracao_s", 0) - 1)
    if t_fim:
        t = min(t_fim + 2, total - 9)
        res.append((t, t + 8.0))
    return res


def riot_json(raiz, proj, jogo):
    p = Path(raiz) / "trabalho" / proj / f"riot_j{jogo}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
