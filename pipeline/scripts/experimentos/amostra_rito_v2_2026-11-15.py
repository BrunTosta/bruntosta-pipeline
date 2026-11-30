"""Amostra V2 (15/11): "O Rito é otimista demais" — refinamento da V1 (saida/amostra_direcao_2026-11-15/, intacta).
Roteiro: saida/amostra_direcao_v2_2026-11-15/ROTEIRO_V2.md. Gera só arquivos novos em
  saida/amostra_direcao_v2_2026-11-15/   e   trabalho/amostra_direcao_v2_2026-11-15/
Não altera o pipeline, não publica. Sem mídia de terceiros: música da Biblioteca de Áudio do YouTube (assets/music/LICENCAS.md),
SFX sintetizados aqui, o resto é a gravação de 14/11 (vídeo, CAM separada, voz do Bruno, jogo e voz do app Rito).
Uso: python scripts/amostra_rito_v2_2026-11-15.py [--plano]
"""
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.signal import butter, sosfilt

RAIZ = Path(__file__).resolve().parent.parent
V = RAIZ / "entrada" / "2026-11-14 16-18-11.mp4"
C = RAIZ / "entrada" / "CAM_2026-11-14_16-18-11.mp4"
CAM = -0.10                    # a CAM está 0,10 s adiantada (correlação de movimento em 3 pontos)
MUSICA = RAIZ / "assets" / "music" / "acao_Like_That__Anno_Domini_Beats.mp3"
M0 = 20.95                     # começa numa batida forte (em 20,0 a faixa abre num respiro)
FONTES = RAIZ / "assets" / "fonts"
OUT = RAIZ / "saida" / "amostra_direcao_v2_2026-11-15"
TMP = RAIZ / "trabalho" / "amostra_direcao_v2_2026-11-15"
SR, FPS = 48000, 60

# ------------------------------------------------------------------ segmentos
# kind: jogo (corte vertical do jogo) | cam (webcam) | cartaz (DERROTA inteira em quadro 16:9 sobre fundo desfocado)
# cx = centro horizontal do corte; top=True usa só a área acima do HUD (484x860) quando a ação está à direita
SEGS = [
    # gancho: a morte congela e o Rito segue falando sobre o quadro parado (logo depois a loja aberta tampava a tela cinza)
    dict(id="h1", kind="jogo", a=1213.90, b=1215.40, cx=940, freeze=4.05, zoom_freeze=True,
         audio=[("a0", 1213.90, 1215.95, 0, 0.0), ("a0", 1216.25, 1219.30, 0, 2.50)]),
    dict(id="m1", kind="jogo", a=1281.85, b=1284.70, cx=1440, top=True, audio=[("a0", 1281.85, 1284.70), ("a2", 1281.85, 1284.70, 6)]),   # a voz da MF vem na faixa do jogo
    dict(id="t1", kind="jogo", a=1291.75, b=1293.40, cx=900, audio=[("a0", 1291.75, 1293.40)]),
    dict(id="d1", kind="jogo", a=1305.05, b=1309.60, cx=950, pip=True, audio=[("a0", 1305.05, 1309.60)]),
    dict(id="r1", kind="jogo", a=1310.85, b=1317.40, cx=1350, top=True, pip=True, audio=[("a0", 1310.85, 1317.40)]),
    dict(id="p0", kind="cam", a=1316.75, b=1317.45, crop="cheia", speed=0.4, audio=[("a2", 1317.40, 1319.15, -14)]),
    dict(id="p1", kind="cam", a=1317.45, b=1319.70, crop="cheia", audio=[("a0", 1317.45, 1319.70)]),
    dict(id="p2", kind="cam", a=1319.70, b=1320.30, crop="cheia", audio=[]),
    dict(id="b1", kind="jogo", a=1653.30, b=1658.90, cx=1150, top=True, audio=[("a0", 1653.30, 1658.90)]),
    dict(id="b2", kind="cam", a=1661.95, b=1664.00, crop="close", audio=[("a0", 1661.95, 1664.00, 5)]),
    dict(id="n0", kind="jogo", a=1729.95, b=1730.20, cx=1170, top=True, audio=[("a0", 1729.95, 1730.20)]),
    dict(id="n1", kind="jogo", a=1730.20, b=1731.00, cx=1170, top=True, speed=0.5, audio=[("a0lento", 1730.20, 1731.00, 4)]),
    dict(id="n2", kind="cartaz", a=1731.00, b=1732.60, audio=[("a0", 1731.00, 1732.60)]),
    dict(id="f1", kind="cartaz", a=1746.35, b=1749.35, frame=1732.60, pip=True, audio=[("a0", 1746.35, 1749.35)]),
]
t = 0.0
for S in SEGS:
    S.setdefault("speed", 1.0)
    S["dur"] = round((S["b"] - S["a"]) / S["speed"] + S.get("freeze", 0), 3)
    S["t0"] = round(t, 3)
    t += S["dur"]
TOTAL = round(t, 3)
SEG = {S["id"]: S for S in SEGS}
SEG["h2"] = dict(a=1216.25, t0=2.50, speed=1.0)          # só para mapear as legendas do resto da frase do Rito


def T(sid, src):
    S = SEG[sid]
    return S["t0"] + (src - S["a"]) / S["speed"]


T_MORTE = SEG["h1"]["t0"] + (SEG["h1"]["b"] - SEG["h1"]["a"])          # quadro da morte (1215,40): começa o freeze
T_TORRE = T("t1", 1292.2)                                                # Riot: torre aliada destruída
T_NEXUS = T("n1", 1730.5)
ROLA = [SEG["b1"]["t0"] + 0.1 + 0.15 * k for k in range(5)]               # 4,5,6,7,8 torres

FALAS = [  # (quem, seg, texto, ini_src, fim_src) — texto conferido (Whisper medium; Rito também no log do app)
    ("rito", "h1", "Fica tranquilo,", 1214.70, 1215.95),
    ("rito", "h2", "a gente consegue recuperar o espaço", 1216.30, 1218.05),
    ("rito", "h2", "e {V}virar{/} a partida.", 1218.05, 1219.30),
    ("mf", "m1", "Estou com um bom pressentimento\\Nquanto a isso.", 1282.00, 1284.70),
    ("bruno", "d1", "É muito {A}difícil{/} jogar LoL,", 1305.10, 1308.45),
    ("bruno", "d1", "meu Deus.", 1308.45, 1309.60),
    ("rito", "r1", "LoL tem dessas, cara.", 1311.00, 1312.80),
    ("rito", "r1", "A partida tá dura,", 1312.85, 1314.10),
    ("rito", "r1", "mas a {V}união{/} do nosso time", 1314.15, 1315.55),
    ("rito", "r1", "vai fazer a gente reverter isso.", 1315.55, 1317.40),
    ("punch", "p1", "MAS O TIME NÃO\\NTEM UNIÃO, RITO.", 1317.48, 1319.70),
    ("rito", "b1", "O time inimigo pegou o Barão,", 1653.50, 1656.05),
    ("rito", "b1", "mas a gente ainda pode defender", 1656.05, 1657.75),
    ("rito", "b1", "e {V}virar{/} esse jogo.", 1657.75, 1658.90),
    ("close", "b2", "Meio difícil, hein?", 1662.00, 1663.30),
    ("close", "b2", "Mas vamos tentar.", 1663.30, 1664.00),
    ("final", "f1", "buscar uma boa luta", 1746.35, 1747.65),
    ("final", "f1", "pra {V}virar{/} o jogo, galera.", 1747.65, 1749.35),
]


# ------------------------------------------------------------------ utilitários
def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit(f"falhou: {' '.join(map(str, cmd))[:600]}\n{r.stderr[-3000:]}")
    return r


def ler_wav(p):
    w = wave.open(str(p))
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return x.reshape(-1, w.getnchannels())


def gravar_wav(p, x):
    w = wave.open(str(p), "wb")
    w.setnchannels(x.shape[1])
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    w.close()


def db(v):
    return 10 ** (v / 20)


ENC = ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "18", "-pix_fmt", "yuv420p", "-r", str(FPS)]


def mascaras(lado, raio=46, borda=6):
    m, b = TMP / f"mask{lado}.png", TMP / f"borda{lado}.png"
    if not m.exists():
        im = Image.new("L", (lado, lado), 0)
        ImageDraw.Draw(im).rounded_rectangle([0, 0, lado - 1, lado - 1], raio, fill=255)
        im.save(m)
        bb = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
        ImageDraw.Draw(bb).rounded_rectangle([0, 0, lado - 1, lado - 1], raio, outline=(255, 255, 255, 235), width=borda)
        bb.save(b)
    return m, b


def corte_jogo(S):
    if S.get("top"):
        w, h = 484, 860
    else:
        w, h = 607, 1080
    x0 = int(min(max(S["cx"] - w / 2, 0), 1920 - w))
    return f"crop={w}:{h}:{x0}:0,scale=1080:1920:flags=lanczos,unsharp=5:5:0.45"


CAM_CROP = {"cheia": "crop=608:1080:576:0", "close": "crop=486:864:637:168"}
CAM_PIP = "crop=640:640:560:330"
CARTAZ_FG = "crop=700:1080:550:0,scale=1080:1666:flags=lanczos"     # banner DERROTA; borda direita em 1250 = antes da webcam do OBS
CARTAZ_BG = "crop=484:860:723:0,scale=1080:1920,boxblur=28:2,eq=brightness=-0.12:saturation=0.9"
CARTAZ_Y = 0


def pip_chain(idx_cam, idx_mask, idx_borda, lado, dur):
    return (f"[{idx_cam}:v]{CAM_PIP},scale={lado}:{lado}:flags=lanczos,format=rgba[pc];[{idx_mask}:v]format=gray,scale={lado}:{lado}[pm];"
            f"[pc][pm]alphamerge[pa];[pa][{idx_borda}:v]overlay=0:0:format=auto,fade=t=in:st=0:d=0.14:alpha=1,"
            f"trim=duration={dur:.3f}[pip]")


def render(S):
    dest = TMP / f"{S['id']}.mp4"
    if dest.exists():
        return dest
    a, d, dur, sp = S["a"], S["b"] - S["a"], S["dur"], S["speed"]
    vel = f",setpts=PTS/{sp}" if sp != 1 else ""
    if S["kind"] == "jogo":
        ins = ["-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", V]
        f = f"[0:v]{corte_jogo(S)}{vel},fps={FPS}"
        if S.get("freeze"):
            f += f",tpad=stop_mode=clone:stop_duration={S['freeze']}"
            if S.get("zoom_freeze"):
                t0 = d
                z = f"if(lt(t,{t0}),1,if(lt(t,{t0 + 0.1}),1+1.2*(t-{t0}),1.12+0.03*(t-{t0 + 0.1})))"
                f += f",scale=w='1080*{z}':h=-2:eval=frame,crop=1080:1920"
        f += "[g]"
        if S.get("pip"):
            m, b = mascaras(400)
            ins += ["-ss", f"{a + CAM:.3f}", "-t", f"{d:.3f}", "-i", C, "-loop", "1", "-i", m, "-loop", "1", "-i", b]
            f += ";" + pip_chain(1, 2, 3, 400, dur) + ";[g][pip]overlay=640:1440:shortest=0[v]"
        else:
            f += ";[g]null[v]"
    elif S["kind"] == "cam":
        ins = ["-ss", f"{a + CAM:.3f}", "-t", f"{d:.3f}", "-i", C]
        f = f"[0:v]{CAM_CROP[S['crop']]},scale=1080:1920:flags=lanczos{vel},fps={FPS}[v]"
    else:  # cartaz
        if S.get("frame"):
            png = TMP / f"{S['id']}_quadro.png"
            run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{S['frame']:.3f}", "-i", V, "-frames:v", "1", png])
            ins = ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", png]
        else:
            ins = ["-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", V]
        f = f"[0:v]split[s0][s1];[s0]{CARTAZ_BG}[bg];[s1]{CARTAZ_FG}[fg];[bg][fg]overlay=0:{CARTAZ_Y},fps={FPS}[g]"
        if S.get("pip"):
            m, b = mascaras(400)
            ins += ["-ss", f"{a + CAM:.3f}", "-t", f"{dur:.3f}", "-i", C, "-loop", "1", "-i", m, "-loop", "1", "-i", b]
            f += ";" + pip_chain(1, 2, 3, 400, dur) + f";[g][pip]overlay=340:1250:shortest=0[v]"
        else:
            f += ";[g]null[v]"
    run(["ffmpeg", "-hide_banner", "-y", *ins, "-filter_complex", f,
         "-map", "[v]", "-an", *ENC, "-t", f"{dur:.3f}", dest])
    return dest


# ------------------------------------------------------------------ áudio
def extrair(tipo, a, b):
    faixa = {"a0": 0, "a0lento": 0, "a1": 1, "a2": 2}[tipo]
    p = TMP / f"{tipo}_{a:.2f}_{b:.2f}.wav"
    if not p.exists():
        af = ["-af", f"asetrate={SR * 0.5:.0f},aresample={SR}"] if tipo == "a0lento" else []
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", V,
             "-map", f"0:a:{faixa}", "-ac", "2", "-ar", str(SR), *af, p])
    return ler_wav(p)


def fade(x, ms=6):
    n = min(int(SR * ms / 1000), len(x) // 2)
    r = np.linspace(0, 1, n, dtype=np.float32)[:, None]
    x = x.copy()
    x[:n] *= r
    x[len(x) - n:] *= r[::-1]
    return x


def trilha_dialogo(n):
    out = np.zeros((n, 2), np.float32)
    for S in SEGS:
        i = int(SR * S["t0"])
        for item in S["audio"]:
            tipo, a, b = item[:3]
            g = db(item[3]) if len(item) > 3 else 1.0
            j = i + (int(SR * item[4]) if len(item) > 4 else 0)
            x = fade(extrair(tipo, a, b)) * g
            x = x[: n - j]
            out[j:j + len(x)] += x
    return out


def env(pontos, n):
    ts = np.array([p[0] for p in pontos]) * SR
    return np.interp(np.arange(n), ts, np.array([p[1] for p in pontos])).astype(np.float32)


def media_movel(x, k):
    c = np.concatenate([[0], np.cumsum(x, dtype=np.float64)])
    i = np.arange(len(x))
    lo, hi = np.clip(i - k // 2, 0, len(x)), np.clip(i + k // 2, 0, len(x))
    return ((c[hi] - c[lo]) / np.maximum(hi - lo, 1)).astype(np.float32)


def trilha_musica(n):
    p = TMP / "musica_bruta.wav"
    if not p.exists():
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{M0}", "-t", f"{TOTAL + 2}", "-i", MUSICA, "-ac", "2", "-ar", str(SR), p])
    m = ler_wav(p)
    m = np.pad(m, ((0, max(0, n - len(m))), (0, 0)))[:n].copy()
    # tape stop na morte: a faixa desacelera até parar em 0,45 s
    i0, L = int(SR * T_MORTE), int(SR * 0.45)
    tt = np.arange(L) / SR
    pos = (tt - tt ** 2 / (2 * 0.45)) * SR + i0
    ts_ = np.zeros((L, 2), np.float32)
    for ch in range(2):
        ts_[:, ch] = np.interp(pos, np.arange(len(m)), m[:, ch])
    ts_ *= np.linspace(1, 0.2, L)[:, None]
    m[i0:i0 + L] = ts_
    m[i0 + L:] *= 1.0
    base = db(-15)
    r1, p0, b1, n0, f1 = (SEG[k]["t0"] for k in ("r1", "p0", "b1", "n0", "f1"))
    g = env([(0, base * 1.8), (0.72, base * 1.8), (1.0, base), (T_MORTE + 0.45, base), (T_MORTE + 0.46, 0), (T_TORRE - 0.01, 0), (T_TORRE, base),
             (r1, base), (p0 - 0.05, base * 2.0), (p0, 0), (b1, 0), (b1 + 0.12, base), (n0 - 0.2, base), (n0, 0),
             (f1, 0), (f1 + 0.03, base * 1.35), (TOTAL - 0.01, base * 1.35), (TOTAL, 0)], n)
    duck = np.ones(n, np.float32)
    for quem, sid, _, s0, s1 in FALAS:
        a0, a1 = int(SR * (T(sid, s0) - 0.08)), int(SR * (T(sid, s1) + 0.15))
        duck[max(0, a0):a1] = db(-5) if sid == "r1" else db(-7)
    duck = media_movel(duck, int(SR * 0.12))
    return m * (g * duck)[:, None]


def synth_sfx(n):
    s = np.zeros(n, np.float32)

    def por(x, t_, vol):
        i = int(SR * t_)
        x = np.asarray(x, np.float32)[: n - i]
        s[i:i + len(x)] += x * vol

    # baque grave no freeze
    tt = np.arange(int(SR * 0.4)) / SR
    f = 75 * np.exp(-tt * 3) + 38
    por(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9) * np.minimum(1, tt * 300), T_MORTE, 0.75)
    # bonk descendente na torre
    tt = np.arange(int(SR * 0.24)) / SR
    f = np.where(tt < 0.09, 620.0, 415.0)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.7 + np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25
    x *= np.where(tt < 0.09, np.exp(-16 * tt), np.exp(-13 * (tt - 0.09))) * np.minimum(1, tt * 400)
    por(sosfilt(butter(2, 2600, "low", fs=SR, output="sos"), x), T_TORRE, 0.45)
    # tiques do placar rolando
    tt = np.arange(int(SR * 0.04)) / SR
    tk = np.sin(2 * np.pi * 1850 * tt) * np.exp(-tt * 120)
    for k, t_ in enumerate(ROLA):
        por(tk, t_, 0.22 + 0.03 * k)
    return np.stack([s, s], axis=1)


def montar_audio():
    n = int(SR * TOTAL)
    dial = trilha_dialogo(n)
    mix = dial + trilha_musica(n) + synth_sfx(n)
    bruto = TMP / "mix_bruto.wav"
    gravar_wav(bruto, mix * 0.8)
    r = run(["ffmpeg", "-hide_banner", "-i", bruto, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    js = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    final = TMP / "mix_final.wav"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", bruto, "-af",
         f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
         f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true", "-ar", str(SR), final])
    return final


# ------------------------------------------------------------------ textos (ASS)
def ts(x):
    x = max(0.0, x)
    return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"


def marcar(txt, base):
    return (txt.replace("{V}", r"{\c&HFFFFFF&\3c&H4A2E00&}").replace("{A}", r"{\c&H4AD8FF&}").replace("{/}", base))


def gerar_ass():
    L = ["[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\nScaledBorderAndShadow: yes\n",
         "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
         "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding"]
    estilos = [("Bruno", 92, "&H00FFFFFF", "&H00000000", 0, 1, 8, 2), ("Rito", 86, "&H00D2E34F", "&H00301800", 0, 1, 8, 2),
               ("Chip", 40, "&H00D2E34F", "&H00301800", 0, 1, 5, 0), ("MF", 80, "&H004AC8F5", "&H00000000", -1, 1, 8, 2),
               ("ChipMF", 40, "&H004AC8F5", "&H00000000", 0, 1, 5, 0), ("Punch", 118, "&H00FFFFFF", "&H00000000", 0, 1, 10, 3),
               ("Placar", 46, "&H00FFFFFF", "&H00000000", 0, 3, 10, 0)]
    for nome, tam, cor, oc, it, bs, out, sh in estilos:
        back, ocf = ("&HA0000000", "&HA0000000") if bs == 3 else ("&H80000000", oc)
        L.append(f"Style: {nome},Anton,{tam},{cor},&H000000FF,{ocf},{back},0,{it},0,0,100,100,1,0,{bs},{out},{sh},5,50,50,0,1")
    L.append("\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text")
    pop = r"{\fscx84\fscy84\t(0,90,\fscx100\fscy100)}"

    def ev(a, b, st, txt, layer=1):
        L.append(f"Dialogue: {layer},{ts(a)},{ts(b)},{st},,0,0,0,,{txt}")

    for quem, sid, txt, s0, s1 in FALAS:
        a, b = T(sid, s0), T(sid, s1)
        if quem == "bruno":
            ev(a, b, "Bruno", r"{\pos(540,1300)}" + pop + marcar(txt, r"{\c&HFFFFFF&}"))
        elif quem == "rito":
            ev(a, b, "Rito", r"{\pos(540,1300)}" + pop + marcar(txt, r"{\c&HD2E34F&\3c&H301800&}"))
        elif quem == "mf":
            ev(a, b, "ChipMF", r"{\pos(540,1190)\fad(80,80)}MISS FORTUNE")
            ev(a, b, "MF", r"{\pos(540,1310)}" + pop + txt)
        elif quem == "punch":
            ev(a, b, "Punch", r"{\pos(540,1460)\fscx72\fscy72\t(0,110,\fscx100\fscy100)}" + txt)
        elif quem == "close":
            ev(a, b, "Bruno", r"{\pos(540,1560)}" + pop + txt)
        else:  # final (sobre a DERROTA)
            ev(a, b, "Rito", r"{\pos(540,1150)}" + pop + marcar(txt, r"{\c&HD2E34F&\3c&H301800&}"))
    # o rótulo do Rito aparece uma vez só, no gancho
    ev(T("h1", 1214.70), SEG["m1"]["t0"], "Chip", r"{\pos(540,1185)\fad(80,120)}RITO · COACH DE IA")
    # placar de torres: só a partir da 1.ª torre que cai na tela; some quando a webcam ocupa a tela
    vis = [(T_TORRE, SEG["p0"]["t0"]), (SEG["b1"]["t0"], SEG["b2"]["t0"]), (SEG["n0"]["t0"], TOTAL)]
    valores = [(T_TORRE, "3")] + [(t_, str(4 + k)) for k, t_ in enumerate(ROLA)] + [(T_NEXUS, r"11 {\c&H4AD8FF&}+ NEXUS")]
    for v0, v1 in vis:
        cortes = sorted({v0, v1, *[t_ for t_, _ in valores if v0 < t_ < v1]})
        for a, b in zip(cortes, cortes[1:]):
            atual = [val for t_, val in valores if t_ <= a + 1e-6]
            if not atual:
                continue
            treme = r"\t(0,70,\fscx135\fscy135)\t(70,240,\fscx100\fscy100)" if any(abs(t_ - a) < 1e-6 for t_, _ in valores) else ""
            ev(a, b, "Placar", r"{\an9\pos(1040,236)}TORRES PERDIDAS {\c&H3C3CFF&" + treme + "}" + atual[-1], 2)
    (TMP / "textos.ass").write_text("\n".join(L) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ principal
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    TMP.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"total {TOTAL:.2f} s | morte {T_MORTE:.2f} | torre {T_TORRE:.2f} | nexus {T_NEXUS:.2f}")
    for S in SEGS:
        print(f"  {S['id']:3} {S['t0']:6.2f}-{S['t0'] + S['dur']:6.2f}  {S['kind']:6} fonte {S['a']:.2f}-{S['b']:.2f} x{S['speed']}")
    if "--plano" in sys.argv:
        return
    segs = [render(S) for S in SEGS]
    lista = TMP / "lista.txt"
    lista.write_text("".join(f"file '{p.as_posix()}'\n" for p in segs), encoding="utf-8")
    bruto = TMP / "video_bruto.mp4"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", bruto])
    audio = montar_audio()
    gerar_ass()
    ass = (TMP / "textos.ass").as_posix().replace(":", "\\:")
    fd = FONTES.as_posix().replace(":", "\\:")
    dest = OUT / "amostra_rito_v2.mp4"
    run(["ffmpeg", "-hide_banner", "-y", "-i", bruto, "-i", audio, "-filter_complex", f"[0:v]subtitles='{ass}':fontsdir='{fd}'[v]",
         "-map", "[v]", "-map", "1:a", *ENC, "-c:a", "aac", "-b:a", "256k", "-t", f"{TOTAL:.3f}", "-movflags", "+faststart", dest])
    leve = OUT / "celular_amostra_rito_v2.mp4"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", dest, "-vf", "scale=720:1280", "-c:v", "libx264", "-crf", "26",
         "-preset", "medium", "-c:a", "aac", "-b:a", "128k", leve])
    print(dest, leve)


if __name__ == "__main__":
    main()
