"""EXPERIMENTO 21/11 (aprovado pelo Bruno): amostra de ~30 s do longo da MF 19/11 com
- legenda progressiva palavra a palavra no estilo D (Kinetic + HUD), palavra falada em destaque, sem adiantar palavras;
- efeitos contextuais SÓ com fato da Riot (kill, double kill, dragão) + 1 efeito de fala (pressão: "cadê minha vida");
- versão horizontal (1920x1080) e teste de compatibilidade vertical (1080x1920);
- medição de sincronia (Whisper de novo no ÁUDIO FINAL) e do tempo de renderização (legenda atual x nova).
Não mexe no pipeline: lê os arquivos do longo de 19/11 e grava só em saida/amostra_legendas_2026-11-21/.
"""
import difflib
import json
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "scripts"))
from overlays_build import ler_roteiro  # noqa: E402

TMPL = RAIZ / "trabalho" / "longo_2026-11-19"
TX = RAIZ / "trabalho" / "shorts_2026-11-19" / "tx_longo_mf"
RIOT = RAIZ / "trabalho" / "2026-11-19_18-45-35" / "riot_j3.json"
OUT = RAIZ / "saida" / "amostra_legendas_2026-11-21"
T0, T1 = 264.5, 299.8                      # trecho no tempo do longo (4:24,5 – 4:59,8): fala + luta + início do time lapse
DUR = T1 - T0
FD = (RAIZ / "assets" / "fonts").as_posix().replace(":", "\\:")
ENC = ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "19", "-b:v", "0", "-maxrate", "30M", "-bufsize", "60M",
       "-pix_fmt", "yuv420p"]
COR = {"R": "&HA34FFF&", "G": "&H2E9AFF&", "B": "&H3DD2FF&"}
NOME = {"R": "RITA", "G": "GOMES", "B": "BRUNO"}
SUB = {"R": "IA AO VIVO", "G": "IA AO VIVO", "B": "AO VIVO"}
CORRIGE = {"hito?": "Rita?", "hito": "Rita"}
FRACAS = {"o", "a", "os", "as", "e", "de", "da", "do", "das", "dos", "com", "que", "no", "na", "em", "um", "uma", "pra", "por"}
OFFSET = 0.0                               # correção global de sincronia (s), decidida pela medição


def ts(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def run(cmd):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)


# ------------------------------------------------------------------ 1. palavras com tempo (mesma fonte do pipeline)
def palavras():
    tr, _ = ler_roteiro(TMPL / "roteiro.json")
    T = json.loads((TX / "transcricao_medium.json").read_text(encoding="utf-8"))["segmentos"]
    lab = {round(x[0], 2): x[2] for x in json.loads((TX / "legendas_auto.json").read_text(encoding="utf-8"))}

    def mapa(rec):
        return next((s["out"] + rec - s["a"] for s in tr if s["vel"] == 100 and s["a"] <= rec <= s["b"]), None)

    ws = []
    for sg in T:
        q = lab.get(round(sg["inicio"], 2), "R")
        q = "R" if q in ("?", "J") else q
        for w0, w1, tx in sg["palavras"]:
            a, b = mapa(w0 + 0.01), mapa(w1 - 0.01)
            tx = tx.strip()
            if a is None or b is None or not tx or not (T0 <= a < T1 - 0.2):
                continue
            tx = CORRIGE.get(tx.lower(), tx)
            ws.append({"a": a - T0 + OFFSET, "b": b - T0 + OFFSET, "q": q, "t": tx})
    ws.sort(key=lambda w: w["a"])
    return ws


def blocos(ws, max_pal=4, max_car=20, pausa=0.35):
    """2–4 palavras: quebra em pontuação, pausa, troca de quem fala; nunca termina em palavra fraca ('o', 'da'…)."""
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
    # palavra fraca no fim do bloco passa para o começo do seguinte (mesmo falante, sem pausa longa)
    for i in reversed(range(len(out) - 1)):
        while (len(out[i]) > 1 and out[i][-1]["t"].lower().strip(",") in FRACAS and out[i + 1][0]["q"] == out[i][-1]["q"]
               and out[i + 1][0]["a"] - out[i][-1]["b"] < 0.8 and len(out[i + 1]) < max_pal):
            out[i + 1].insert(0, out[i].pop())
    # bloco de 1 palavra no fim de uma frase junta-se ao anterior se couber
    res = []
    for b in out:
        if (res and len(b) == 1 and res[-1][-1]["q"] == b[0]["q"] and b[0]["a"] - res[-1][-1]["b"] < pausa
                and len(" ".join(x["t"] for x in res[-1] + b)) <= max_car + 6 and len(res[-1]) < 5
                and not re.search(r"[.!?]$", res[-1][-1]["t"])):
            res[-1] += b
        else:
            res.append(b)
    return res


# ------------------------------------------------------------------ 2. estilo D (Kinetic + HUD)
LAY = {
    "H": dict(W=1920, H=1080, x=830, y=880, fs=84, tag_x=560, tag_y=748, tag_fs=27, slot=(390, 450), s=1.0),
    "V": dict(W=1080, H=1920, x=540, y=1112, fs=88, tag_x=270, tag_y=972, tag_fs=28, slot=(540, 790), s=0.9),
}


def cab(L):
    return ("[Script Info]\nScriptType: v4.00+\n"
            f"PlayResX: {L['W']}\nPlayResY: {L['H']}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
            "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
            "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            "Style: D,Anton,60,&H00FFFFFF,&H000000FF,&H00140C1E,&H96000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")


def ev(layer, a, b, txt):
    return f"Dialogue: {layer},{ts(a)},{ts(b)},D,,0,0,0,,{txt}\n"


def legendas_d(bls, L):
    s = []
    fim_ant = {}
    for k, bl in enumerate(bls):
        q = bl[0]["q"]
        c = COR[q]
        prox = bls[k + 1][0]["a"] if k + 1 < len(bls) else DUR
        fim = min(bl[-1]["b"] + 0.35, prox - 0.02)
        pal = [w["t"].upper() for w in bl]
        base = (f"{{\\an2\\pos({L['x']},{L['y']})\\fnAnton\\fs{L['fs']}\\bord7\\3c&H140C1E&\\shad5\\4a&H40&\\fsp2\\fad(60,0)}}"
                if k == 0 or bls[k - 1][-1]["b"] < bl[0]["a"] - 0.5 else
                f"{{\\an2\\pos({L['x']},{L['y']})\\fnAnton\\fs{L['fs']}\\bord7\\3c&H140C1E&\\shad5\\4a&H40&\\fsp2}}")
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
                    partes.append(f"{{\\alpha&HFF&\\fscy100}}{p}")   # ainda não falada: ocupa o lugar, mas invisível
            s.append(ev(5, a, b, (base if i == 0 else base.replace("\\fad(60,0)", "")) + " ".join(partes)))
        # etiqueta HUD do falante (desliza só quando muda quem fala ou depois de silêncio)
        cont = fim_ant.get(q) is not None and bl[0]["a"] - fim_ant[q] < 1.0 and k > 0 and bls[k - 1][0]["q"] == q
        s.append(etiqueta(q, bl[0]["a"] - 0.05, fim, L, entra=not cont))
        fim_ant[q] = fim
    return "".join(s)


def etiqueta(q, a, b, L, entra=True):
    c = COR[q]
    sc = L["s"]
    w = int((len(NOME[q]) + len(SUB[q]) + 5) * L["tag_fs"] * 0.72 + 40)
    h = int(L["tag_fs"] * 1.5)
    x0, y0 = L["tag_x"], L["tag_y"]
    mv = (lambda dx: f"\\move({x0 - 40},{y0},{x0},{y0},0,140)") if entra else (lambda dx: f"\\pos({x0},{y0})")
    fad = "\\fad(120,120)" if entra else "\\fad(0,120)"
    return (ev(3, a, b, f"{{\\an7{mv(0)}\\1c&H2A1610&\\1a&H20&\\bord0\\shad0{fad}\\p1}}m 0 0 l {w - 22} 0 l {w} 22 l {w} {h} l 0 {h}{{\\p0}}")
            + ev(4, a, b, f"{{\\an7{mv(0)}\\1c{c}\\bord0\\shad0{fad}\\p1}}m 0 0 l 7 0 l 7 {h} l 0 {h}{{\\p0}}")
            + ev(4, a, b, (f"{{\\an4" + (f"\\move({x0 - 20},{y0 + h // 2},{x0 + 20},{y0 + h // 2},0,140)" if entra else f"\\pos({x0 + 20},{y0 + h // 2})")
                           + f"\\fnBahnschrift\\b1\\fs{L['tag_fs']}\\c{c}\\bord0\\shad0\\fsp5{fad}}}▸ {NOME[q]}{{\\c&HBBBBBB&}} · {SUB[q]}"))
            ) if sc else ""


# ------------------------------------------------------------------ 3. efeitos contextuais (biblioteca inicial, vetorial)
def fx_kill(t, vitima, L):
    x, y = L["slot"]
    r = int(46 * L["s"])
    mira = (f"m {-r} 0 b {-r} {-r * 0.55:.0f} {-r * 0.55:.0f} {-r} 0 {-r} b {r * 0.55:.0f} {-r} {r} {-r * 0.55:.0f} {r} 0 "
            f"b {r} {r * 0.55:.0f} {r * 0.55:.0f} {r} 0 {r} b {-r * 0.55:.0f} {r} {-r} {r * 0.55:.0f} {-r} 0 "
            f"m {-r + 9} 0 b {-r + 9} {r * 0.5:.0f} {-r * 0.5:.0f} {r - 9} 0 {r - 9} b {r * 0.5:.0f} {r - 9} {r - 9} {r * 0.5:.0f} {r - 9} 0 "
            f"b {r - 9} {-r * 0.5:.0f} {r * 0.5:.0f} {-r + 9} 0 {-r + 9} b {-r * 0.5:.0f} {-r + 9} {-r + 9} {-r * 0.5:.0f} {-r + 9} 0")
    cruz = f"m -4 {-r - 14} l 4 {-r - 14} l 4 {-r + 16} l -4 {-r + 16} m -4 {r - 16} l 4 {r - 16} l 4 {r + 14} l -4 {r + 14} " \
           f"m {-r - 14} -4 l {-r + 16} -4 l {-r + 16} 4 l {-r - 14} 4 m {r - 16} -4 l {r + 14} -4 l {r + 14} 4 l {r - 16} 4"
    a, b = t, t + 1.35
    pos = f"\\an7\\pos({x - int(150 * L['s'])},{y})"
    return (ev(6, a, b, f"{{{pos}\\1c&H3C3CFF&\\bord2\\3c&H140C1E&\\shad0\\fscx170\\fscy170\\t(0,130,\\fscx100\\fscy100)\\t(0,500,\\frz90)\\fad(0,220)\\p1}}{mira} {cruz}{{\\p0}}")
            + ev(6, a, b, f"{{\\an4\\pos({x - int(80 * L['s'])},{y - int(12 * L['s'])})\\fnAnton\\fs{int(70 * L['s'])}\\c&HFFFFFF&\\bord6\\3c&H140C1E&\\shad3"
                          f"\\fsp3\\fscx60\\t(0,120,\\fscx100)\\fad(0,220)}}KILL")
            + ev(6, a + 0.08, b, f"{{\\an4\\pos({x - int(78 * L['s'])},{y + int(34 * L['s'])})\\fnBahnschrift\\b1\\fs{int(28 * L['s'])}\\c&H3C3CFF&"
                                 f"\\bord3\\3c&H140C1E&\\shad0\\fsp4\\fad(100,220)}}{vitima.upper()}"))


def fx_multikill(t, n, L):
    x, y = L["slot"]
    nome = {2: "DOUBLE KILL", 3: "TRIPLE KILL", 4: "QUADRA KILL", 5: "PENTA KILL"}[n]
    a, b = t, t + 1.8
    fs = int(104 * L["s"])
    tre = "\\t(0,60,\\frz-3)\\t(60,120,\\frz3)\\t(120,180,\\frz-1)\\t(180,240,\\frz0)"
    return (ev(7, a, b, f"{{\\an5\\pos({x},{y + 10})\\fnAnton\\fs{fs}\\c&H3DD2FF&\\bord9\\3c&H140C1E&\\shad6\\4a&H30&\\fsp4"
                        f"\\fscx210\\fscy210\\t(0,140,\\fscx100\\fscy100){tre}\\fad(0,260)}}{nome}")
            + ev(6, a, a + 0.35, f"{{\\an5\\pos({x},{y + 10})\\fnAnton\\fs{fs}\\c&HFFFFFF&\\alpha&H60&\\bord0\\shad0\\blur8"
                                 f"\\fscx100\\fscy100\\t(0,350,\\fscx190\\fscy190\\alpha&HFF&)}}{nome}")
            + ev(7, a + 0.15, b, f"{{\\an5\\pos({x},{y + int(76 * L['s'])})\\fnBahnschrift\\b1\\fs{int(26 * L['s'])}\\c&HDDDDDD&\\bord3"
                                 f"\\3c&H140C1E&\\fsp6\\fad(120,260)}}CONFIRMADO PELA RIOT"))


def fx_objetivo(t, texto, cor, L):
    x, y = L["slot"]
    w, h = int(470 * L["s"]), int(64 * L["s"])
    x0, y0 = x - w // 2, y - h // 2
    a, b = t, t + 2.4
    return (ev(6, a, b, f"{{\\an7\\move({x0},{y0 - 30},{x0},{y0},0,160)\\1c&H2A1610&\\1a&H18&\\bord0\\shad0\\fad(100,250)\\p1}}"
                        f"m 0 0 l {w - 22} 0 l {w} 22 l {w} {h} l 22 {h} l 0 {h - 22}{{\\p0}}")
            + ev(7, a, b, f"{{\\an7\\move({x0},{y0 - 30},{x0},{y0},0,160)\\1c{cor}\\bord0\\shad0\\fad(100,250)\\p1}}m 0 0 l 9 0 l 9 {h - 22} l 0 {h - 22}{{\\p0}}")
            + ev(7, a, b, f"{{\\an5\\move({x + 4},{y - 30},{x + 4},{y},0,160)\\fnBahnschrift\\b1\\fs{int(31 * L['s'])}\\c&HFFFFFF&\\bord0\\shad0"
                          f"\\fsp3\\fad(100,250)}}{{\\c{cor}}}▲{{\\c&HFFFFFF&}} {texto}"))


def fx_pressao(t, L, area=None):
    """Borda vermelha pulsando 2x (só nas bordas: não tapa a luta)."""
    W, H = (area or (L["W"], L["H"]))
    e = int(min(W, H) * 0.11)
    barras = f"m 0 0 l {W} 0 l {W} {e} l 0 {e} m 0 {H - e} l {W} {H - e} l {W} {H} l 0 {H} m 0 0 l {e} 0 l {e} {H} l 0 {H} m {W - e} 0 l {W} 0 l {W} {H} l {W - e} {H}"
    a, b = t, t + 1.3
    return ev(2, a, b, f"{{\\an7\\pos(0,0)\\1c&H2020E0&\\alpha&HFF&\\bord0\\shad0\\blur{e // 2}"
                       f"\\t(0,250,\\alpha&H70&)\\t(250,600,\\alpha&HD0&)\\t(600,850,\\alpha&H70&)\\t(850,1300,\\alpha&HFF&)\\p1}}{barras}{{\\p0}}")


def efeitos(ws, L, area=None):
    """Eventos da Riot dentro do trecho (tempo do longo → tempo da amostra) + 1 efeito de fala, sem sobrepor no mesmo lugar."""
    riot = json.loads(RIOT.read_text(encoding="utf-8"))
    tr, _ = ler_roteiro(TMPL / "roteiro.json")
    g0 = riot["inicio_jogo_na_gravacao_s"]

    def out(tj):
        r = g0 + tj
        s = next((s for s in tr if s["vel"] == 100 and s["a"] <= r <= s["b"]), None)
        return None if s is None else s["out"] + r - s["a"] - T0

    lista = []
    multi = {round(k["t"], 1): k["multikill"] for k in riot["kills"] if k.get("especial") == "KILL_MULTI"}
    for k in riot["kills"]:
        if k.get("assassino") != riot["campeao"]:
            continue
        t = out(k["t"])
        if t is None or not (0 <= t < DUR - 1):
            continue
        n = multi.get(round(k["t"], 1))
        lista.append((t, "multi", n, f"{n}-kill (Riot)") if n else (t, "kill", k["vitima"], f"kill no {k['vitima']} (Riot)"))
    nomes_dragao = {"EARTH_DRAGON": "DRAGÃO DA MONTANHA", "WATER_DRAGON": "DRAGÃO DO OCEANO", "AIR_DRAGON": "DRAGÃO DAS NUVENS",
                    "FIRE_DRAGON": "DRAGÃO INFERNAL", "BARON_NASHOR": "BARÃO", "RIFTHERALD": "ARAUTO"}
    for m in riot["monstros"]:
        t = out(m["t"])
        if t is not None and 0 <= t < DUR - 1 and m["nossa"] and m["monstro"] in nomes_dragao:
            lista.append((t, "obj", nomes_dragao[m["monstro"]] + " · NOSSO", f"{m['monstro']} nosso (Riot)"))
    # fala: pressão quando o Bruno reclama da vida (palavra exata no áudio)
    for w in ws:
        if w["q"] == "B" and re.search(r"cad[eê]", w["t"].lower()):
            lista.append((w["a"], "pressao", None, f"fala do Bruno '{w['t']}…' (sugestão, precisa de OK)"))
            break
    lista.sort()
    s, livre, log = [], -1.0, []
    for t, tipo, arg, motivo in lista:
        if tipo == "pressao":
            s.append(fx_pressao(t, L, area))
            log.append((round(t, 2), tipo, motivo))
            continue
        t2 = max(t, livre + 0.1)          # mesmo lugar (topo central): um de cada vez
        if tipo == "kill":
            s.append(fx_kill(t2, arg, L)); livre = t2 + 1.35
        elif tipo == "multi":
            s.append(fx_multikill(t2, arg, L)); livre = t2 + 1.8
        elif tipo == "obj":
            s.append(fx_objetivo(t2, arg, "&H3A7BC8&", L)); livre = t2 + 2.4
        log.append((round(t2, 2), tipo, motivo))
    return "".join(s), log


# ------------------------------------------------------------------ 4. legenda ATUAL do pipeline no mesmo trecho (base de comparação)
def ass_atual():
    L = (TMPL / "legendas.ass").read_text(encoding="utf-8").split("\n")
    out = []
    for ln in L:
        if not ln.startswith("Dialogue:"):
            out.append(ln)
            continue
        p = ln.split(",", 9)
        def sec(x):
            h, m, s_ = x.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s_)
        a, b = sec(p[1]) - T0, sec(p[2]) - T0
        if b <= 0 or a >= DUR:
            continue
        p[1], p[2] = ts(a), ts(b)
        out.append(",".join(p))
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ 5. render e medições
def loudnorm_args():
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(TMPL / "mix.wav"), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    js = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    return (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
            f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")


def render_h(ass, dest, af):
    a = ass.as_posix().replace(":", "\\:")
    t = time.perf_counter()
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{T0}", "-t", f"{DUR}", "-i", TMPL / "longo_bruto_ffmpeg.mp4",
         "-ss", f"{T0}", "-t", f"{DUR}", "-i", TMPL / "mix.wav", "-map", "0:v", "-map", "1:a",
         "-vf", f"subtitles='{a}':fontsdir='{FD}'", *ENC, "-af", af, "-ar", "48000", "-c:a", "aac", "-b:a", "256k",
         "-shortest", "-movflags", "+faststart", dest])
    return time.perf_counter() - t


def render_v(ass, dest, af):
    """Teste de compatibilidade vertical: jogo (sem HUD de baixo nem webcam) em cima, faixa da legenda, webcam embaixo,
    rodapé livre para a interface do Shorts/TikTok."""
    a = ass.as_posix().replace(":", "\\:")
    f = ("[0:v]split[g][c];[g]crop=1055:938:200:0,scale=1080:960[jg];[c]crop=386:218:1255:862,scale=1080:610[cam];"
         "color=c=0x140C1E:s=1080x1920:r=60[bg];[bg][jg]overlay=0:0:shortest=1[v1];[v1][cam]overlay=0:1130[v2];"
         f"[v2]subtitles='{a}':fontsdir='{FD}'[v]")
    t = time.perf_counter()
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{T0}", "-t", f"{DUR}", "-i", TMPL / "longo_bruto_ffmpeg.mp4",
         "-ss", f"{T0}", "-t", f"{DUR}", "-i", TMPL / "mix.wav", "-filter_complex", f, "-map", "[v]", "-map", "1:a", *ENC,
         "-af", af, "-ar", "48000", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", dest])
    return time.perf_counter() - t


def norm(x):
    return re.sub(r"[^\wáàâãéêíóôõúç]", "", x.lower())


def medir_sincronia(ws):
    """Whisper (medium, já instalado) de novo, agora no ÁUDIO FINAL do trecho; compara o início de cada palavra igual."""
    from whisper_gpu import carregar_modelo
    import numpy as np
    wav = OUT / "_audio_final.wav"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{T0}", "-t", f"{DUR}", "-i", TMPL / "mix.wav",
         "-ac", "1", "-ar", "16000", wav])
    pcm = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(wav), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    y = np.frombuffer(pcm, np.int16).astype("float32") / 32768
    m = carregar_modelo("medium")
    seg, _ = m.transcribe(y, language="pt", vad_filter=False, word_timestamps=True, condition_on_previous_text=False)
    novo = [(w.start, w.end, w.word.strip()) for s in seg for w in (s.words or [])]
    wav.unlink(missing_ok=True)
    A = [norm(w["t"]) for w in ws]
    B = [norm(w[2]) for w in novo]
    sm = difflib.SequenceMatcher(a=A, b=B, autojunk=False)
    dif = []
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            dif.append(ws[blk.a + k]["a"] - novo[blk.b + k][0])
    if not dif:
        return {"palavras_comparadas": 0}
    ab = sorted(abs(d) for d in dif)
    return {"palavras_legenda": len(ws), "palavras_audio_final": len(novo), "palavras_comparadas": len(dif),
            "desvio_medio_ms": round(1000 * statistics.mean(dif)), "mediana_abs_ms": round(1000 * statistics.median(ab)),
            "p90_abs_ms": round(1000 * ab[int(0.9 * (len(ab) - 1))]), "max_abs_ms": round(1000 * ab[-1]),
            "abaixo_150ms_pct": round(100 * sum(1 for d in ab if d < 0.15) / len(ab))}


def main():
    global OFFSET
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    rel = {}
    ws = palavras()
    if "--medir" in sys.argv or not (OUT / "sincronia.json").exists():
        sinc = medir_sincronia(ws)
        (OUT / "sincronia.json").write_text(json.dumps(sinc, indent=1, ensure_ascii=False), encoding="utf-8")
    sinc = json.loads((OUT / "sincronia.json").read_text(encoding="utf-8"))
    print("sincronia (antes da correção):", sinc)
    # correção global só se houver atraso/adiantamento sistemático > 40 ms
    if abs(sinc.get("desvio_medio_ms", 0)) > 40:
        OFFSET = -sinc["desvio_medio_ms"] / 1000
        ws = palavras()
    rel["sincronia_medida"] = sinc
    rel["correcao_global_ms"] = round(OFFSET * 1000)
    bls = blocos(ws)
    rel["blocos"] = [" ".join(w["t"] for w in b) + f"  [{b[0]['q']}]" for b in bls]
    for fmt in ("H", "V"):
        L = LAY[fmt]
        fx, log = efeitos(ws, L, area=(1080, 960) if fmt == "V" else None)
        (OUT / f"legendas_d_{fmt}.ass").write_text(cab(L) + fx + legendas_d(bls, L), encoding="utf-8")
        rel[f"efeitos_{fmt}"] = log
    (OUT / "legendas_atual.ass").write_text(ass_atual(), encoding="utf-8")
    af = loudnorm_args()
    t_atual = render_h(OUT / "legendas_atual.ass", OUT / "_base_legenda_atual.mp4", af)
    t_novo = render_h(OUT / "legendas_d_H.ass", OUT / "amostra_D_horizontal.mp4", af)
    t_v = render_v(OUT / "legendas_d_V.ass", OUT / "amostra_D_vertical.mp4", af)
    rel["render_s"] = {"legenda_atual_H": round(t_atual, 1), "estilo_D_H": round(t_novo, 1), "estilo_D_V": round(t_v, 1),
                       "diferenca_pct_H": round(100 * (t_novo - t_atual) / t_atual)}
    (OUT / "relatorio.json").write_text(json.dumps(rel, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(rel, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
