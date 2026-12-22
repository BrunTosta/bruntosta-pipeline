"""RIFT POP v2 (17/11) — ajustes pedidos pelo Bruno depois da v1:
  1. CORTES nunca no meio de uma fala: cada corte é encaixado nos tempos das palavras (Whisper) com respiro de 0,4 s.
  2. CÂMERA que "redimensiona a tela pra pegar a jogada limpa": zoom de verdade, quadro a quadro (OpenCV), abre pra caber a luta
     (barra verde do Bruno + barras vermelhas por perto), fecha no Veigar quando está calmo e dá um "soco" de zoom na kill/morte.
  3. MEMES na hora certa, sem problema de direitos: o próprio Bruno vira o meme (webcam grande no centro, fundo escurecido,
     tremidinha) + figurinha Twemoji (CC-BY 4.0: crédito na descrição) quicando. O pacote de memes da pasta é quase todo de
     anime/filme (regra 6) e por isso NÃO foi usado.
  4. SOM que combina com o ambiente: nada de "pim" agudo; whoosh grave e suave nos cortes, "thump" grave nas figurinhas/kills.
     Sons sintetizados aqui (sem direitos).
  5. Explosões de palavra só nas 2–3 palavras-chave de cada Short, sem a estrela geométrica.
Reaproveita a v1 (scripts/short_rift_pop.py) sem alterá-la. Não publica. Uso: .venv\\Scripts\\python.exe -X utf8 scripts\\short_rift_pop_v2.py [nome ...]
"""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import short_rift_pop as rp  # noqa: E402

ps, V2 = rp.ps, rp.V2
FPS, SR, W, H = rp.FPS, rp.SR, rp.W, rp.H
OUT = RAIZ / "saida" / "rift_pop_v2_2026-11-17"
TMP = RAIZ / "trabalho" / "rift_pop_v2_2026-11-17"
rp.TMP = TMP
rp.estrela = lambda *a, **k: "m 0 0 l 1 0 1 1"      # sem geometria atrás das palavras
EMOJI = RAIZ / "assets" / "emojis"

SHORTS = {
    "nao_morri": {
        "segs": [(874.9, 890.3), (912.0, 932.4)],
        "gancho": "A IA DISSE QUE\nEU NÃO MORRI…",
        "saltos": {1: "30 SEGUNDOS DEPOIS…"},
        "chaves": ["morri", "38", "besteirinha"],
        "reacoes": [(882.0, 884.2)],
        "memes": [(886.4, "sunglasses", 2.4), (920.0, "skull", 2.6), (928.6, "clown", 3.4)],
        "impactos": [914.3],
    },
    "sou_forte": {
        "segs": [(1919.4, 1931.0), (1932.6, 1954.3), (1956.8, 1960.0)],
        "gancho": "FALEI PRA IA QUE\nEU SOU FORTE…",
        "saltos": {},
        "chaves": ["forte", "avisei", "vitória"],
        "reacoes": [],
        "memes": [(1929.6, "sunglasses", 2.0), (1941.3, "clown", 3.0), (1951.2, "skull", 2.4)],
        "impactos": [1935.3, 1942.3],
        "vitoria": 1953.0,
    },
    "zed_vai_morrer": {
        "segs": [(749.9, 756.6), (759.4, 765.9), (793.5, 800.5)],
        "gancho": "A IA ME CORTOU\nAO VIVO",
        "saltos": {2: "40 SEGUNDOS DEPOIS…"},
        "chaves": ["morrer", "vivo", "lindo"],
        "reacoes": [],
        "memes": [(752.0, "fire", 2.2), (760.2, "clown", 2.6), (799.2, "joy", 2.2)],
        "impactos": [],
    },
}


# ------------------------------------------------------------------ 1. cortes encaixados nas palavras
def palavras_rec():
    T = json.loads((RAIZ / "trabalho" / rp.PROJ / "transcricao_medium.json").read_text(encoding="utf-8"))["segmentos"]
    return [(w0, min(w1, w0 + 0.9)) for s in T for w0, w1, _ in s["palavras"]]   # Whisper às vezes estica a última palavra


def encaixar(segs, ws, respiro=0.4):
    out = []
    for a, b in segs:
        for _ in range(3):
            for w0, w1 in ws:
                if w0 < b < w1 + 0.25:          # corte no meio da palavra (ou colado nela): espera terminar
                    b = w1 + respiro
                if w0 - 0.1 < a < w1:           # entrada no meio da palavra: começa antes dela
                    a = w0 - 0.2
        out.append((round(a, 2), round(b, 2)))
    for i in range(1, len(out)):              # sem sobreposição
        if out[i][0] < out[i - 1][1]:
            out[i] = (out[i - 1][1], out[i][1])
    return out


# ------------------------------------------------------------------ 2. câmera com zoom (quadro a quadro)
def trilha(a, b, impactos, passo=0.25):
    """(t, cx, cy, altura_da_janela) a 4 Hz: segue o Bruno; abre pra caber inimigos por perto; soco de zoom nos impactos."""
    cap = cv2.VideoCapture(str(rp.REC))
    pts, eu = [], (960.0, 480.0)
    t = a
    while t <= b + 1e-6:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        alvos = []
        if ok:
            br = V2._barras(fr)
            if br["verde"]:
                eu = min(br["verde"], key=lambda p: abs(p[0] - eu[0]) + abs(p[1] - eu[1]))
            alvos = [p for p in br["vermelho"] if abs(p[0] - eu[0]) < 650 and abs(p[1] - eu[1]) < 420]
        xs = [eu[0]] + [p[0] for p in alvos]
        ys = [eu[1] + 70] + [p[1] + 70 for p in alvos]          # a barra fica acima do corpo
        larg = max(xs) - min(xs) + 360
        alt = max(ys) - min(ys) + 520
        h = float(np.clip(max(alt, larg * 16 / 9), 700, 1080))   # calmo: 700 (zoom ~1,5x); luta: abre até 1080
        pts.append([t - a, (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, h])
        t += passo
    cap.release()
    arr = np.array(pts)
    from scipy.ndimage import median_filter
    arr[:, 1:] = median_filter(arr[:, 1:], size=(5, 1), mode="nearest")
    sm, ult = [], None
    for p in arr:
        if ult is None:
            ult = p[1:].copy()
        else:
            k = 0.5 if p[3] > ult[2] else 0.12               # abre depressa, fecha devagar
            ult = np.array([0.75 * ult[0] + 0.25 * p[1], 0.75 * ult[1] + 0.25 * p[2], ult[2] + k * (p[3] - ult[2])])
        sm.append([p[0], *ult])
    sm = np.array(sm)
    for t0 in impactos:                                        # soco de zoom: fecha 22 % por 0,7 s
        if a <= t0 <= b:
            m = np.clip(1 - np.abs(sm[:, 0] - (t0 - a)) / 0.7, 0, 1)
            sm[:, 3] *= 1 - 0.22 * m
    return sm


def render_jogo(a, b, impactos, dest, vitoria=None):
    if dest.exists():
        return dest
    tab = rp.intervalos_tab(a, b, vitoria)
    dest.with_suffix(".tab.json").write_text(json.dumps(tab), encoding="utf-8")
    tr = trilha(a, b, impactos)
    n = int(round((b - a) * FPS))
    tq = np.arange(n) / FPS
    cx, cy, hh = (np.interp(tq, tr[:, 0], tr[:, i]) for i in (1, 2, 3))
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(rp.REC), "-r", str(FPS),
                            "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=10 ** 8)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", *ps.ENC, str(dest)], stdin=subprocess.PIPE)
    bx, by, bw, bh = rp.BLUR_CAM_JOGO
    tam = 1920 * 1080 * 3
    i = 0
    while i < n:
        buf = dec.stdout.read(tam)
        if len(buf) < tam:
            break
        fr = np.frombuffer(buf, np.uint8).reshape(1080, 1920, 3).copy()
        roi = fr[by:by + bh, bx:bx + bw]                       # webcam embutida no jogo: borrada e escura (privacidade)
        # 20/11 (Bruno): "não é pra tentar tirar o sofá do fundo" → a webcam embutida no jogo fica como foi gravada
        t = tq[i]
        if any(x0 <= t <= x1 for x0, x1 in tab):               # placar com nicks: borrado
            fr = (cv2.GaussianBlur(fr, (0, 0), 18) * 0.85).astype(np.uint8)
        h = hh[i]
        w = h * 9 / 16
        tremor = sum(14 * np.sin(95 * t) * max(0.0, 1 - abs(t - (t0 - a)) / 0.35) for t0 in impactos if a <= t0 <= b)
        x0 = float(np.clip(cx[i] - w / 2 + tremor, 0, 1920 - w))
        y0 = float(np.clip(cy[i] - h * 0.46 + 0.6 * tremor, 0, 1080 - h))
        M = np.float32([[W / w, 0, -x0 * W / w], [0, H / h, -y0 * H / h]])
        out = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR)
        enc.stdin.write(out.tobytes())
        i += 1
    dec.stdout.close()
    dec.wait()
    enc.stdin.close()
    enc.wait()
    return dest


# ------------------------------------------------------------------ 4. sons sintetizados (graves, suaves)
def whoosh(d=0.42):
    n = int(d * SR)
    t = np.arange(n) / SR
    ruido = np.random.default_rng(3).standard_normal(n)
    # passa-baixa que abre e fecha (varredura) + envelope suave
    out, y = np.zeros(n), 0.0
    corte = 0.02 + 0.10 * np.sin(np.pi * t / d) ** 2
    for i in range(n):
        y += corte[i] * (ruido[i] - y)
        out[i] = y
    env = np.sin(np.pi * t / d) ** 2
    return (out * env / (np.abs(out).max() + 1e-9) * 0.35).astype(np.float32)


def thump(d=0.38, f0=88, f1=42):
    n = int(d * SR)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t * 14)
    fase = 2 * np.pi * np.cumsum(f) / SR
    env = (1 - np.exp(-t * 300)) * np.exp(-t * 9)
    return (np.sin(fase) * env * 0.8).astype(np.float32)


def trilha_sfx(eventos, total):
    n = int(total * SR)
    s = np.zeros(n, np.float32)
    sons = {"whoosh": whoosh(), "thump": thump(), "thump_forte": thump(0.5, 100, 38) * 1.25}
    for nome, t0 in eventos:
        x = sons[nome]
        i = int(max(0, t0) * SR)
        x = x[: max(0, n - i)]
        s[i:i + len(x)] += x
    return np.stack([s, s], axis=1)


# ------------------------------------------------------------------ um Short
def produzir(nome):
    cfg = dict(SHORTS[nome])
    ws = palavras_rec()
    cfg["segs"] = encaixar(cfg["segs"], ws)
    print(f"{nome}: cortes encaixados {cfg['segs']}")
    pasta = TMP / nome
    pasta.mkdir(parents=True, exist_ok=True)
    mask, anel = rp.artes()
    segs, t = [], 0.0
    for a, b in cfg["segs"]:
        segs.append({"a": a, "b": b, "out": t})
        t += b - a
    total = t

    def mapa(rec):
        return next((s["out"] + rec - s["a"] for s in segs if s["a"] <= rec <= s["b"]), None)

    jogos = [render_jogo(s["a"], s["b"], cfg["impactos"], pasta / f"jogo_{i}.mp4", cfg.get("vitoria")) for i, s in enumerate(segs)]
    cams = [rp.render_cam(s["a"], s["b"], pasta / f"cam_{i}.mp4") for i, s in enumerate(segs)]
    for nomearq, lst in (("jogo.mp4", jogos), ("cam.mp4", cams)):
        (pasta / "l.txt").write_text("".join(f"file '{p.as_posix()}'\n" for p in lst), encoding="utf-8")
        ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", pasta / "l.txt", "-c", "copy", pasta / nomearq])

    # palavras com falante
    T = json.loads((RAIZ / "trabalho" / rp.PROJ / "transcricao_medium.json").read_text(encoding="utf-8"))["segmentos"]
    lab = {round(x[0], 2): x[2] for x in json.loads((RAIZ / "trabalho" / rp.PROJ / "legendas_auto.json").read_text(encoding="utf-8"))}
    palavras = []
    for sg in T:
        q = lab.get(round(sg["inicio"], 2), "B")
        q = q if q in rp.CORES else "R"
        for w0, w1, txt in sg["palavras"]:
            o = mapa(w0 + 0.01)
            if o is None:
                continue
            txt = rp.CORRIGE.get(txt.strip().lower(), txt.strip())
            if not txt.endswith("…"):
                txt = txt.rstrip(",.!;:?")
            if txt in ("-9", "1", ""):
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
    memes = [(mapa(t0), em, d) for t0, em, d in cfg["memes"] if mapa(t0) is not None]
    memes = [(o, em, min(d, total - o)) for o, em, d in memes]
    reac = [(mapa(a), mapa(b) or total) for a, b in cfg["reacoes"] if mapa(a) is not None]
    cfg["_impactos_out"] = [mapa(x) for x in cfg["impactos"] if mapa(x) is not None]
    rp.montar_ass(cfg, palavras, segs, total, rita, pasta / "texto.ass")
    # memes: fundo escurece (vinheta) durante a figurinha
    L = (pasta / "texto.ass").read_text(encoding="utf-8").rstrip("\n").split("\n")
    for o, em, d in memes:
        L.append(f"Dialogue: 0,{ps.ts(o)},{ps.ts(o + d)},Box,,0,0,0,,{{\\an7\\pos(0,0)\\1c&H000000&\\alpha&HFF&\\t(0,150,\\alpha&H60&)"
                 f"\\bord0\\shad0\\fad(0,200)\\p1}}m 0 0 l 1080 0 1080 1920 0 1920{{\\p0}}")
    (pasta / "texto.ass").write_text("\n".join(L) + "\n", encoding="utf-8")

    # áudio
    n = int(total * SR)
    dial = np.zeros((n, 2), np.float32)
    for s in segs:
        x = ps.ler(rp.REC, "0:a:0", s["a"], s["b"] - s["a"])
        f = min(len(x), 720)
        x[:f] *= np.linspace(0, 1, f)[:, None]
        x[-f:] *= np.linspace(1, 0, f)[:, None]
        i = int(s["out"] * SR)
        x = x[: n - i]
        dial[i:i + len(x)] += x
    mus = ps.ler(RAIZ / "assets" / "music" / rp.MUSICA, "0:a:0", 8.0, total + 1)[:n]
    mus = np.pad(mus, ((0, n - len(mus)), (0, 0)))
    base = np.full(n, 0.10)
    for a, b in reac + [(o, o + d) for o, _, d in memes]:
        base[int(a * SR):int(min(b, total) * SR)] = 0.0       # na reação/meme a música some: o silêncio vende a piada
    base = ps.media_movel(base, int(0.15 * SR))
    db = 20 * np.log10(np.sqrt(ps.media_movel((dial.mean(axis=1) ** 2).astype(np.float64), int(0.05 * SR)) + 1e-12) + 1e-9)
    duck = ps.media_movel(1 - 0.65 * np.clip((db + 42) / 14, 0, 1), int(0.25 * SR))
    fade = np.minimum(1, np.minimum(np.arange(n) / (0.3 * SR), (n - np.arange(n)) / (0.8 * SR)))
    mus = mus * (base * duck * fade)[:, None]
    ev = [("whoosh", s["out"] - 0.2) for s in segs[1:]] + [("thump", o) for o, _, _ in memes]
    ev += [("thump_forte", t0) for t0 in cfg["_impactos_out"]]
    sfx = trilha_sfx(ev, total) * 0.55
    mix = pasta / "mix.wav"
    ps.gravar(mix, (dial + mus + sfx) * 0.85)
    r = ps.run(["ffmpeg", "-hide_banner", "-i", mix, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    js = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    mixf = pasta / "mix_final.wav"
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", mix, "-af",
            f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
            f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true", "-ar", str(SR), mixf])

    # webcam: centro grande nas reações, nos memes e no placar borrado
    tabs = []
    for i, s in enumerate(segs):
        for x0, x1 in json.loads((pasta / f"jogo_{i}.tab.json").read_text(encoding="utf-8")):
            if x1 - x0 >= 1.2:
                tabs.append((s["out"] + max(0.0, x0), s["out"] + min(x1, s["b"] - s["a"])))
    grandes = []
    for jan in sorted(reac + [(o, o + d) for o, _, d in memes] + tabs):
        if grandes and jan[0] <= grandes[-1][1] + 0.3:
            grandes[-1] = (grandes[-1][0], max(grandes[-1][1], jan[1]))
        else:
            grandes.append(jan)
    mud = rp.plano_pip(palavras, grandes, total)
    esc = rp.expr_degrau(mud, 3, pop=True)
    cx, cy = rp.expr_degrau(mud, 1), rp.expr_degrau(mud, 2)
    lado = f"2*trunc({rp.PIP}*({esc})/2)"
    lado_anel = f"2*trunc(({rp.PIP}*({esc}))*{(rp.PIP * 2 + 80) / (rp.PIP * 2)}/2)"
    pf_ = TMP / "fontes"
    pf_.mkdir(exist_ok=True)
    for src in (ps.FONTE, RAIZ / "assets" / "fonts" / "Anton-Regular.ttf", Path("C:/Windows/Fonts/seguibl.ttf")):
        (pf_ / src.name).write_bytes(src.read_bytes())
    ass = (pasta / "texto.ass").as_posix().replace(":", "\\:")
    fd = pf_.as_posix().replace(":", "\\:")
    ins = ["-i", pasta / "jogo.mp4", "-i", pasta / "cam.mp4", "-i", mixf, "-loop", "1", "-i", mask, "-loop", "1", "-i", anel]
    fc = (f"[1:v]format=rgba[c0];[3:v]format=gray,scale={rp.PIP * 2}:{rp.PIP * 2}[m];[c0][m]alphamerge[c1];"
          f"[c1]scale=w='{lado}':h='{lado}':eval=frame[c2];"
          f"[4:v]format=rgba,scale=w='{lado_anel}':h='{lado_anel}':eval=frame[an];"
          f"[0:v]subtitles='{ass}':fontsdir='{fd}'[b0];"
          f"[b0][an]overlay=x='{cx}-overlay_w/2':y='{cy}-overlay_h/2':eval=frame[v1];"
          f"[v1][c2]overlay=x='{cx}-overlay_w/2':y='{cy}-overlay_h/2':eval=frame[v2];")
    ult, idx = "v2", 5
    for o, em, d in memes:                                   # figurinha quicando ao lado do rosto
        ins += ["-loop", "1", "-t", f"{total:.3f}", "-i", EMOJI / f"{em}_512.png"]
        k = f"min(1,max(0,(t-{o:.3f})/0.22))"
        s = f"2*trunc(300*({k})*(1+0.35*sin(3.1416*{k}))/2+1)"
        fc += (f"[{idx}:v]format=rgba,scale=w='{s}':h='{s}':eval=frame,"
               f"rotate=a='0.18*sin(6.28*1.6*(t-{o:.3f}))':c=none:ow=420:oh=420[e{idx}];"
               f"[{ult}][e{idx}]overlay=x='800-overlay_w/2':y='1180-overlay_h/2':eval=frame:enable='between(t,{o:.3f},{o + d:.3f})'[v{idx}];")
        ult, idx = f"v{idx}", idx + 1
    # legendas por cima de tudo (segunda passada só com as falas e textos)
    fc += f"[{ult}]format=yuv420p[v]"
    (pasta / "fc.txt").write_text(fc, encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / f"short_{nome}.mp4"
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ins, "-/filter_complex", pasta / "fc.txt",
            "-map", "[v]", "-map", "2:a", *ps.ENC, "-r", str(FPS), "-c:a", "aac", "-b:a", "256k", "-t", f"{total:.3f}",
            "-movflags", "+faststart", dest])
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", dest, "-vf", "scale=720:1280", "-c:v", "libx264", "-crf", "24",
            "-preset", "medium", "-c:a", "aac", "-b:a", "128k", OUT / f"celular_short_{nome}.mp4"])
    print(f"  {dest.name}: {total:.1f} s · {len(memes)} memes · {len(mud)} posições da webcam")
    return dest


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for nm in sys.argv[1:] or list(SHORTS):
        produzir(nm)
