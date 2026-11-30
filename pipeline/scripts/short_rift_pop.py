"""SHORT "RIFT POP" (17/11) — estilo novo, pedido do Bruno: "design totalmente remodelado, dinâmico; gameplay ocupando a tela
toda; webcam dinâmica pulando de posição; palavras animadas". Avulso: não altera o pipeline nem os Shorts agendados; não publica.

Linguagem visual:
  - JOGO EM TELA CHEIA (9:16): janela 608x1080 que segue a barra de vida verde do Bruno (detector do short_v2), zoom leve,
    tremor nas kills/mortes. A webcam embutida no jogo (canto inferior direito) é BORRADA (privacidade: aparece o sofá).
  - WEBCAM FLUTUANTE: quadrado arredondado só com o rosto do Bruno (recorte que exclui o resto do quarto), moldura dourada;
    PULA de posição a cada troca de quem fala (com "pop" de escala) e CRESCE no centro nas reações.
  - RITA: selo rosa "RITA · IA" no topo + onda sonora real (showwaves da fala) enquanto ela fala.
  - LEGENDA CINÉTICA: 1–3 palavras por vez (tempos do Whisper), a palavra dita acende na cor de quem fala; PALAVRAS-CHAVE
    "explodem" (fonte Anton gigante, amarela, inclinada, com estrela girando atrás + pop).
  - GANCHO: frase grande nos 2 primeiros segundos; cartão de salto de tempo ("30 SEGUNDOS DEPOIS…"); flash nos cortes.
  - SOM: falas da mistura; música da Biblioteca do YouTube que ABAIXA nas falas e SOME nas reações; whoosh/pop/impacto; -14 LUFS.
Uso: .venv\\Scripts\\python.exe -X utf8 scripts\\short_rift_pop.py [nome ...]
"""
import importlib.util
import json
import random
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
_spec = importlib.util.spec_from_file_location("ps", RAIZ / "scripts" / "producao_shorts_16-11.py")
ps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ps)
import short_v2 as V2  # noqa: E402  (detector da barra de vida)

PROJ = "2026-11-17_01-04-28"
REC = RAIZ / "entrada" / "2026-11-17 01-04-28.mp4"
CAMV = RAIZ / "entrada" / "CAM_2026-11-17_01-04-28.mp4"
CAM_OFF = -0.10
CAM_ROSTO = (360, 90, 720, 720)        # x, y, w, h na webcam 1920x1080: só o Bruno (o sofá fica fora, x > 1230)
BLUR_CAM_JOGO = (1235, 845, 445, 235)  # webcam embutida no jogo (x, y, w, h) → borrada
OUT = RAIZ / "saida" / "rift_pop_2026-11-17"
TMP = RAIZ / "trabalho" / "rift_pop_2026-11-17"
FPS, SR = 60, 48000
W, H = 1080, 1920
PIP = 380                               # lado da webcam flutuante
ANCORAS = [(262, 430), (818, 990), (818, 430), (262, 990)]
CENTRO_GRANDE = (540, 760, 1.75)
MUSICA = "acao_Shake__Anno_Domini_Beats.mp3"
CORES = {"B": "&H3DD2FF&", "R": "&HA34FFF&", "G": "&H2E9AFF&"}     # dourado, rosa, laranja (ASS = BGR)
CORRIGE = {"hito?": "Rita?", "hito": "Rita", "zedit": "Zed te"}

SHORTS = {
    "nao_morri": {
        "segs": [(874.9, 890.3), (912.0, 932.4)],
        "gancho": "A IA DISSE QUE\nEU NÃO MORRI…",
        "saltos": {1: "30 SEGUNDOS DEPOIS…"},
        "chaves": ["morri", "morreu", "38", "ignite", "besteirinha", "acontece"],
        "reacoes": [(882.0, 884.2), (928.3, 932.4)],
        "impactos": [914.3],
    },
    "sou_forte": {
        "segs": [(1919.4, 1931.0), (1932.6, 1954.3), (1956.8, 1960.0)],
        "gancho": "FALEI PRA IA QUE\nEU SOU FORTE…",
        "saltos": {},
        "chaves": ["vitória", "forte", "subestimando", "avisei", "complicou", "complicar"],
        "reacoes": [(1925.9, 1931.0), (1941.2, 1947.0)],
        "impactos": [1935.3, 1942.3],
        "vitoria": 1953.0,
    },
    "zed_vai_morrer": {
        "segs": [(749.9, 756.6), (759.4, 765.9), (793.5, 800.5)],
        "gancho": "A IA ME CORTOU\nAO VIVO",
        "saltos": {2: "40 SEGUNDOS DEPOIS…"},
        "chaves": ["morrer", "vivo", "prever", "três", "lindo"],
        "reacoes": [(749.9, 754.4), (799.0, 800.5)],
        "impactos": [],
    },
}


def ts(t):
    return ps.ts(t)


# ------------------------------------------------------------------ jogo: janela que segue o Bruno
def trilha_x(a, b, passo=0.25):
    cap = cv2.VideoCapture(str(REC))
    xs, ult = [], 960.0
    t = a
    while t <= b + 1e-6:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        if ok:
            vd = V2._barras(fr)["verde"]
            if vd:
                ult = min(vd, key=lambda p: abs(p[0] - ult))[0]
        xs.append((t - a, ult))
        t += passo
    cap.release()
    v = np.array([x for _, x in xs])
    if len(v) > 4:
        from scipy.ndimage import median_filter
        v = median_filter(v, size=5, mode="nearest")
    sm, e = [], v[0]
    for x in v:
        e = 0.82 * e + 0.18 * x
        sm.append(e)
    pts = [(tt, float(min(1920 - 608, max(0, cx - 304)))) for (tt, _), cx in zip(xs, sm)]
    return pts[::2] + ([pts[-1]] if len(pts) % 2 == 0 else [])


def expr_pl(pts):
    e = f"{pts[-1][1]:.1f}"
    for (t0, v0), (t1, v1) in reversed(list(zip(pts, pts[1:]))):
        e = f"if(lt(t,{t1:.3f}),{v0:.1f}+({v1 - v0:.1f})*(t-{t0:.3f})/{max(t1 - t0, 1e-3):.3f},{e})"
    return e


def intervalos_tab(a, b, vitoria=None):
    """Placar (TAB) aberto = centro escuro (limiar 0,50 do motor F5): aí o jogo fica borrado (nicks de outros jogadores)."""
    import motor_sinais as S
    e = np.array(S.estatisticas_video(REC, a, b - a)["escuro_centro"])
    m = e > 0.5
    if vitoria is not None:
        m[int(max(0, vitoria - a) * 10):] = False
    out, ini = [], None
    for i, v in enumerate(list(m) + [False]):
        if v and ini is None:
            ini = i
        elif not v and ini is not None:
            out.append([ini / 10 - 0.15, i / 10 + 0.15])
            ini = None
    junt = []
    for x in out:
        if junt and x[0] - junt[-1][1] < 0.5:
            junt[-1][1] = x[1]
        else:
            junt.append(x)
    return junt


def render_jogo(a, b, impactos, dest, vitoria=None):
    if dest.exists():
        return dest
    d = b - a
    tab = intervalos_tab(a, b, vitoria)
    dest.with_suffix(".tab.json").write_text(json.dumps(tab), encoding="utf-8")
    en_tab = "+".join(f"between(t,{x0:.2f},{x1:.2f})" for x0, x1 in tab) or "0"
    x = expr_pl(trilha_x(a, b))
    tremor = "+".join(f"18*sin(90*t)*max(0,1-abs(t-{t0 - a:.3f})/0.35)*gte(t,{t0 - a - 0.02:.3f})" for t0 in impactos if a <= t0 <= b) or "0"
    bx, by, bw, bh = BLUR_CAM_JOGO
    f = (f"[0:v]split[a][b];[b]crop={bw}:{bh}:{bx}:{by},boxblur=40:4,eq=brightness=-0.45:saturation=0.4[bl];[a][bl]overlay={bx}:{by}[g0];"
         f"[g0]split[g1][g2];[g2]boxblur=26:2,eq=brightness=-0.12[gb];[g1][gb]overlay=0:0:enable='{en_tab}'[g];"
         f"[g]crop=608:1080:'{x}':0,scale=1146:2036:flags=lanczos,fps={FPS},"
         f"crop={W}:{H}:'33+({tremor})':'58+0.6*({tremor})',format=yuv420p[v]")
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", REC,
            "-filter_complex", f, "-map", "[v]", "-an", *ps.ENC, "-t", f"{d:.3f}", dest])
    return dest


def render_cam(a, b, dest):
    if dest.exists():
        return dest
    d = b - a
    x, y, w, h = CAM_ROSTO
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{a + CAM_OFF:.3f}", "-t", f"{d:.3f}", "-i", CAMV,
            "-vf", f"crop={w}:{h}:{x}:{y},scale={PIP * 2}:{PIP * 2}:flags=lanczos,eq=saturation=1.12:contrast=1.05,fps={FPS},format=yuv420p",
            "-an", *ps.ENC, "-t", f"{d:.3f}", dest])
    return dest


# ------------------------------------------------------------------ artes fixas
def artes():
    TMP.mkdir(parents=True, exist_ok=True)
    n = PIP * 2
    mask = TMP / "mask.png"
    if not mask.exists():
        im = Image.new("L", (n, n), 0)
        ImageDraw.Draw(im).rounded_rectangle([0, 0, n - 1, n - 1], radius=int(n * 0.22), fill=255)
        im.save(mask)
    anel = TMP / "anel.png"
    if not anel.exists():
        m = 40
        im = Image.new("RGBA", (n + 2 * m, n + 2 * m), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([m - 10, m - 10, n + m + 9, n + m + 9], radius=int(n * 0.24), outline=(255, 210, 61, 255), width=14)
        glow = im.filter(ImageFilter.GaussianBlur(14))
        out = Image.alpha_composite(glow, im)
        ImageDraw.Draw(out).rounded_rectangle([m - 3, m - 3, n + m + 2, n + m + 2], radius=int(n * 0.225), outline=(20, 12, 30, 255), width=6)
        out.save(anel)
    return mask, anel


# ------------------------------------------------------------------ texto cinético (ASS)
def estrela(r1, r2, pontas=12):
    pts = []
    for i in range(pontas * 2):
        r = r1 if i % 2 == 0 else r2
        a = np.pi * i / pontas
        pts.append((r * np.cos(a), r * np.sin(a)))
    s = f"m {pts[0][0]:.0f} {pts[0][1]:.0f} " + " ".join(f"l {x:.0f} {y:.0f}" for x, y in pts[1:])
    return s


def montar_ass(cfg, palavras, segs, total, rita, dest):
    random.seed(7)
    L = ["[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\n",
         "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
         "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
         "Style: Cap,Segoe UI Black,104,&H00FFFFFF,&H000000FF,&H00140C1E,&H96000000,0,0,0,0,100,100,0,0,1,9,4,5,40,40,0,1",
         "Style: Slam,Anton,200,&H003DE0FF,&H000000FF,&H00140C1E,&HA0000000,0,0,0,0,100,100,2,0,1,12,8,5,30,30,0,1",
         "Style: Hook,Anton,132,&H00FFFFFF,&H000000FF,&H00140C1E,&HA0000000,0,0,0,0,100,100,2,0,1,11,7,5,40,40,0,1",
         "Style: Box,Segoe UI Black,40,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1",
         "Style: Chip,Segoe UI Black,54,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,3,0,1,0,0,5,0,0,0,1",
         "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    chaves = [c.lower() for c in cfg["chaves"]]
    # blocos de 1–3 palavras (sem misturar falantes), cada um até a próxima fala ou +0,5 s
    blocos, atual = [], []
    for w in palavras:
        if atual and (w["q"] != atual[-1]["q"] or len(atual) >= 3 or len(" ".join(x["txt"] for x in atual + [w])) > 15
                      or w["t0"] - atual[-1]["t1"] > 0.45 or any(c in atual[-1]["txt"].lower() for c in chaves)
                      or any(c in w["txt"].lower() for c in chaves)):
            blocos.append(atual)
            atual = []
        atual.append(w)
    if atual:
        blocos.append(atual)
    slams = []
    for i, bl in enumerate(blocos):
        a = bl[0]["t0"]
        fim = min(bl[-1]["t1"] + 0.5, blocos[i + 1][0]["t0"] if i + 1 < len(blocos) else total)
        q = bl[0]["q"]
        texto = " ".join(x["txt"] for x in bl).upper()
        chave = any(c in texto.lower() for c in chaves)
        if chave:
            rot = random.choice([-6, -4, 4, 6])
            L.append(f"Dialogue: 1,{ts(a)},{ts(fim)},Slam,,0,0,0,,{{\\pos(540,1490)\\frz{rot}\\fscx170\\fscy170"
                     f"\\t(0,110,\\fscx92\\fscy92)\\t(110,190,\\fscx100\\fscy100)\\fad(0,120)}}{texto}")
            L.append(f"Dialogue: 0,{ts(a)},{ts(fim)},Box,,0,0,0,,{{\\an5\\pos(540,1490)\\bord0\\shad0\\1c&HA34FFF&\\alpha&H40&"
                     f"\\fscx40\\fscy40\\t(0,160,\\fscx100\\fscy100)\\t(0,{int((fim - a) * 1000)},\\frz-40)\\fad(0,120)\\p1}}{estrela(250, 165)}{{\\p0}}")
            slams.append(a)
            continue
        # palavra a palavra: a palavra dita acende
        for k, w in enumerate(bl):
            w0 = w["t0"] if k else a
            w1 = bl[k + 1]["t0"] if k + 1 < len(bl) else fim
            partes = []
            for j, x in enumerate(bl):
                txt = x["txt"].upper()
                partes.append(f"{{\\c{CORES[q]}}}{txt}{{\\c&HFFFFFF&}}" if j == k else txt)
            pop = r"\fscx72\fscy72\t(0,90,\fscx106\fscy106)\t(90,150,\fscx100\fscy100)" if k == 0 else ""
            L.append(f"Dialogue: 1,{ts(w0)},{ts(w1)},Cap,,0,0,0,,{{\\pos(540,1560){pop}}}{' '.join(partes)}")
    # selo da Rita
    for a, b in rita:
        L.append(f"Dialogue: 3,{ts(a)},{ts(b)},Box,,0,0,0,,{{\\an5\\pos(540,165)\\1c&H2A1426&\\3c&HA34FFF&\\bord5\\shad0\\fscx60\\fscy60"
                 f"\\t(0,120,\\fscx100\\fscy100)\\fad(0,150)\\p1}}m 58 0 l 578 0 b 610 0 636 26 636 58 b 636 90 610 116 578 116 "
                 f"l 58 116 b 26 116 0 90 0 58 b 0 26 26 0 58 0{{\\p0}}")
        L.append(f"Dialogue: 4,{ts(a)},{ts(b)},Chip,,0,0,0,,{{\\an4\\pos(258,165)\\c&HA34FFF&\\fscx60\\fscy60\\t(0,120,\\fscx100\\fscy100)"
                 f"\\fad(0,150)}}● RITA · IA")
    # gancho
    linhas = cfg["gancho"].split("\n")
    for i, ln in enumerate(linhas):
        t0 = 0.05 + 0.22 * i
        L.append(f"Dialogue: 5,{ts(t0)},{ts(2.3)},Hook,,0,0,0,,{{\\pos(540,{560 + 150 * i})\\frz{-3 if i % 2 == 0 else 3}"
                 f"\\fscx190\\fscy190\\t(0,120,\\fscx94\\fscy94)\\t(120,200,\\fscx100\\fscy100)\\fad(0,220)"
                 f"{'\\c&H3DE0FF&' if i == len(linhas) - 1 else ''}}}{ln}")
    L.append(f"Dialogue: 4,{ts(0)},{ts(2.3)},Box,,0,0,0,,{{\\an7\\pos(0,0)\\1c&H000000&\\alpha&H70&\\bord0\\shad0\\fad(0,220)\\p1}}m 0 0 l 1080 0 1080 1920 0 1920{{\\p0}}")
    # cortes: flash + cartão de salto de tempo
    for i, s in enumerate(segs[1:], 1):
        t0 = s["out"]
        L.append(f"Dialogue: 6,{ts(t0)},{ts(t0 + 0.16)},Box,,0,0,0,,{{\\an7\\pos(0,0)\\1c&HFFFFFF&\\bord0\\shad0\\fad(0,140)\\p1}}m 0 0 l 1080 0 1080 1920 0 1920{{\\p0}}")
        if i in cfg["saltos"]:
            L.append(f"Dialogue: 5,{ts(t0)},{ts(t0 + 1.25)},Hook,,0,0,0,,{{\\pos(540,700)\\fs124\\frz-3\\c&HFFFFFF&\\3c&HA34FFF&"
                     f"\\fscx40\\fscy40\\t(0,140,\\fscx104\\fscy104)\\t(140,220,\\fscx100\\fscy100)\\fad(0,200)}}{cfg['saltos'][i]}")
    # impactos: flash curto
    for t0 in cfg.get("_impactos_out", []):
        L.append(f"Dialogue: 6,{ts(t0)},{ts(t0 + 0.12)},Box,,0,0,0,,{{\\an7\\pos(0,0)\\1c&HFFFFFF&\\alpha&H40&\\bord0\\shad0\\fad(0,110)\\p1}}m 0 0 l 1080 0 1080 1920 0 1920{{\\p0}}")
    dest.write_text("\n".join(L) + "\n", encoding="utf-8")
    return slams


# ------------------------------------------------------------------ webcam flutuante: onde e de que tamanho, a cada instante
def plano_pip(palavras, reacoes_out, total):
    """Lista de (t, cx, cy, escala): muda de âncora quando troca quem fala; vai pro centro grande nas reações."""
    mud, ult_q, k = [(0.0, 818, 1080, 1.0)], None, 0
    for w in palavras:
        if w["q"] != ult_q and w["t0"] > 2.3:
            k = (k + 1) % len(ANCORAS)
            mud.append((w["t0"], *ANCORAS[k], 1.0))
        ult_q = w["q"]
    for a, b in reacoes_out:
        mud = [m for m in mud if not (a <= m[0] < b)]
        antes = ([m for m in mud if m[0] < a] or [(0.0, 818, 990, 1.0)])[-1]
        mud += [(a, *CENTRO_GRANDE), (b, *antes[1:])]
    mud.sort()
    limpo = []
    for m in mud:
        if limpo and m[0] - limpo[-1][0] < 0.9 and m[3] == 1.0 and limpo[-1][3] == 1.0 and len(limpo) > 1:
            limpo[-1] = (limpo[-1][0], *m[1:])      # trocas muito seguidas: fica na última
        else:
            limpo.append(m)
    return limpo


def expr_degrau(mud, idx, pop=False):
    e = None
    for i in range(len(mud) - 1, -1, -1):
        t0, v = mud[i][0], mud[i][idx]
        val = f"{v:.3f}*(1-0.22*max(0,1-(t-{t0:.3f})/0.16))" if pop else f"{v:.1f}"
        e = val if e is None else f"if(lt(t,{mud[i + 1][0]:.3f}),{val},{e})"
    return e


# ------------------------------------------------------------------ um Short
def produzir(nome):
    cfg = SHORTS[nome]
    pasta = TMP / nome
    pasta.mkdir(parents=True, exist_ok=True)
    mask, anel = artes()
    segs, t = [], 0.0
    for a, b in cfg["segs"]:
        segs.append({"a": a, "b": b, "out": t})
        t += b - a
    total = t

    def mapa(rec):
        return next((s["out"] + rec - s["a"] for s in segs if s["a"] <= rec <= s["b"]), None)

    # vídeo de fundo e webcam
    jogos = [render_jogo(s["a"], s["b"], cfg["impactos"], pasta / f"jogo_{i}.mp4", cfg.get("vitoria")) for i, s in enumerate(segs)]
    cams = [render_cam(s["a"], s["b"], pasta / f"cam_{i}.mp4") for i, s in enumerate(segs)]
    for nomearq, lst in (("jogo.mp4", jogos), ("cam.mp4", cams)):
        (pasta / "l.txt").write_text("".join(f"file '{p.as_posix()}'\n" for p in lst), encoding="utf-8")
        ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", pasta / "l.txt", "-c", "copy", pasta / nomearq])

    # palavras (Whisper) com o falante, só as que caem nos cortes
    T = json.loads((RAIZ / "trabalho" / PROJ / "transcricao_medium.json").read_text(encoding="utf-8"))["segmentos"]
    lab = {round(x[0], 2): x[2] for x in json.loads((RAIZ / "trabalho" / PROJ / "legendas_auto.json").read_text(encoding="utf-8"))}
    palavras = []
    for sg in T:
        q = lab.get(round(sg["inicio"], 2), "B")
        q = q if q in CORES else "R"
        for w0, w1, txt in sg["palavras"]:
            o = mapa(w0 + 0.01)
            if o is None:
                continue
            txt = txt.strip()
            txt = CORRIGE.get(txt.lower(), txt)
            if not txt.endswith("…"):
                txt = txt.rstrip(",.!;:")
            if txt in ("-9.", "1"):
                continue
            palavras.append({"t0": o, "t1": o + (w1 - w0), "txt": txt, "q": q})
    palavras.sort(key=lambda w: w["t0"])
    rita = []
    for w in palavras:
        if w["q"] == "R":
            if rita and w["t0"] - rita[-1][1] < 0.8:
                rita[-1][1] = w["t1"] + 0.3
            else:
                rita.append([w["t0"], w["t1"] + 0.3])
    reac = [(mapa(a), mapa(min(b, s["b"])) or total) for a, b in cfg["reacoes"] for s in segs if s["a"] <= a <= s["b"]]
    cfg["_impactos_out"] = [mapa(x) for x in cfg["impactos"] if mapa(x) is not None]
    slams = montar_ass(cfg, palavras, segs, total, rita, pasta / "texto.ass")

    # áudio: falas + música (abaixa nas falas, some nas reações) + SFX
    n = int(total * SR)
    dial = np.zeros((n, 2), np.float32)
    for s in segs:
        x = ps.ler(REC, "0:a:0", s["a"], s["b"] - s["a"])
        f = min(len(x), 480)
        x[:f] *= np.linspace(0, 1, f)[:, None]
        x[-f:] *= np.linspace(1, 0, f)[:, None]
        i = int(s["out"] * SR)
        x = x[: n - i]
        dial[i:i + len(x)] += x
    mus = ps.ler(RAIZ / "assets" / "music" / MUSICA, "0:a:0", 8.0, total + 1)[:n]
    mus = np.pad(mus, ((0, n - len(mus)), (0, 0)))
    base = np.full(n, 0.11)
    for a, b in reac:
        base[int(a * SR):int(min(b + 0.3, total) * SR)] = 0.0
    base = ps.media_movel(base, int(0.15 * SR))
    db = 20 * np.log10(np.sqrt(ps.media_movel((dial.mean(axis=1) ** 2).astype(np.float64), int(0.05 * SR)) + 1e-12) + 1e-9)
    duck = ps.media_movel(1 - 0.65 * np.clip((db + 42) / 14, 0, 1), int(0.25 * SR))
    fade = np.minimum(1, np.minimum(np.arange(n) / (0.3 * SR), (n - np.arange(n)) / (0.8 * SR)))
    mus = mus * (base * duck * fade)[:, None]
    ev = [("ON_FULLCAM_CUT", s["out"], {}) for s in segs[1:]] + [("ON_CHAT_CARD_ENTER", t0, {}) for t0 in slams]
    ev += [("ON_DRAMATIC_ZOOM", t0, {}) for t0 in cfg["_impactos_out"]] + [("ON_WEBCAM_STICKER_ENTER", 0.05, {})]
    sfx, _ = ps.SM.build_sfx_audio_track(ps.SM.eventos(ev), total, SR, volume_geral_db=-7.0)
    mix = pasta / "mix.wav"
    ps.gravar(mix, (dial + mus + sfx[:n]) * 0.85)
    r = ps.run(["ffmpeg", "-hide_banner", "-i", mix, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    js = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    mixf = pasta / "mix_final.wav"
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", mix, "-af",
            f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
            f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true", "-ar", str(SR), mixf])

    # composição
    # placar borrado (TAB) = momento de foco no Bruno: a webcam vai pro centro grande
    tabs = []
    for i, s in enumerate(segs):
        for x0, x1 in json.loads((pasta / f"jogo_{i}.tab.json").read_text(encoding="utf-8")):
            if x1 - x0 >= 1.2:
                tabs.append((s["out"] + max(0.0, x0), s["out"] + min(x1, s["b"] - s["a"])))
    grandes = sorted(reac + [t for t in tabs if not any(r0 <= t[0] <= r1 for r0, r1 in reac)])
    mud = plano_pip(palavras, grandes, total)
    esc = expr_degrau(mud, 3, pop=True)
    cx, cy = expr_degrau(mud, 1), expr_degrau(mud, 2)
    lado = f"2*trunc({PIP}*({esc})/2)"
    lado_anel = f"2*trunc(({PIP}*({esc}))*{(PIP * 2 + 80) / (PIP * 2)}/2)"
    en_rita = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in rita) or "0"
    pf_ = TMP / "fontes"
    pf_.mkdir(exist_ok=True)
    for src in (ps.FONTE, RAIZ / "assets" / "fonts" / "Anton-Regular.ttf", Path("C:/Windows/Fonts/seguibl.ttf")):
        (pf_ / src.name).write_bytes(src.read_bytes())
    ass = (pasta / "texto.ass").as_posix().replace(":", "\\:")
    fd = pf_.as_posix().replace(":", "\\:")
    fc = (f"[1:v]format=rgba[c0];[3:v]format=gray,scale={PIP * 2}:{PIP * 2}[m];[c0][m]alphamerge[c1];"
          f"[c1]scale=w='{lado}':h='{lado}':eval=frame[c2];"
          f"[4:v]format=rgba,scale=w='{lado_anel}':h='{lado_anel}':eval=frame[an];"
          f"[2:a]showwaves=s=230x76:mode=cline:rate={FPS}:colors=hotpink,format=rgba,colorkey=0x000000:0.2:0.1[wv];"
          f"[0:v][an]overlay=x='{cx}-overlay_w/2':y='{cy}-overlay_h/2':eval=frame[v1];"
          f"[v1][c2]overlay=x='{cx}-overlay_w/2':y='{cy}-overlay_h/2':eval=frame[v2];"
          f"[v2][wv]overlay=x=575:y=127:enable='{en_rita}'[v3];"
          f"[v3]subtitles='{ass}':fontsdir='{fd}',format=yuv420p[v]")
    (pasta / "fc.txt").write_text(fc, encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / f"short_{nome}.mp4"
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", pasta / "jogo.mp4", "-i", pasta / "cam.mp4", "-i", mixf,
            "-loop", "1", "-i", mask, "-loop", "1", "-i", anel, "-/filter_complex", pasta / "fc.txt",
            "-map", "[v]", "-map", "2:a", *ps.ENC, "-r", str(FPS), "-c:a", "aac", "-b:a", "256k", "-t", f"{total:.3f}",
            "-movflags", "+faststart", dest])
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", dest, "-vf", "scale=720:1280", "-c:v", "libx264", "-crf", "24",
            "-preset", "medium", "-c:a", "aac", "-b:a", "128k", OUT / f"celular_short_{nome}.mp4"])
    print(f"{dest.name}: {total:.1f} s · {len(palavras)} palavras · {len(slams)} explosões · {len(mud)} posições da webcam · Rita {len(rita)}x")
    return dest


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for nm in sys.argv[1:] or list(SHORTS):
        produzir(nm)
