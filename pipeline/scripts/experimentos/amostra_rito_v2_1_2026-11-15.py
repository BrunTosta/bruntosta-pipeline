"""Amostra V2.1 (15/11): "O Rito é otimista demais" — V2 + pontos do Gemini + experimento de webcam dinâmica (PiP).
Gera DUAS versões com a MESMA edição para comparar o sistema de webcam:
  --modo dinamica  (padrão): webcam em PiP que aparece/some/cresce conforme a cena (posições decididas cena a cena)
  --modo estatica          : controle — webcam fixa no topo o vídeo inteiro, jogo embaixo
Saída: saida/amostra_direcao_v2_1_2026-11-15/   Temporários: trabalho/amostra_direcao_v2_1_2026-11-15/<modo>/
V1 e V2 ficam intactas. Não altera o pipeline, não publica. Sem mídia de terceiros (música da Biblioteca de Áudio do YouTube,
SFX sintetizados aqui, resto = gravação de 14/11 com CAM separada).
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
CAM = -0.10
MUSICA = RAIZ / "assets" / "music" / "acao_Like_That__Anno_Domini_Beats.mp3"
M0 = 20.95
FONTES = RAIZ / "assets" / "fonts"
MODO = sys.argv[sys.argv.index("--modo") + 1] if "--modo" in sys.argv else "dinamica"
assert MODO in ("dinamica", "estatica")
OUT = RAIZ / "saida" / "amostra_direcao_v2_1_2026-11-15"
TMP = RAIZ / "trabalho" / "amostra_direcao_v2_1_2026-11-15" / MODO
COMUM = RAIZ / "trabalho" / "amostra_direcao_v2_1_2026-11-15" / "comum"
SR, FPS = 48000, 60
DIN = MODO == "dinamica"

# ------------------------------------------------------------------ PiP: decisões cena a cena (só no modo dinâmico)
# pip = (x, y, lado, inicio_no_segmento, entrada)   entrada: "pop" (rápido, cômico) | "fade" (suave, momento calmo) | "segue" (continua)
SEGS = [
    # gancho: luta/morte sem webcam; no freeze, enquanto o Rito continua, o rosto impassível do Bruno salta (real, naquele instante)
    dict(id="h1", kind="jogo", a=1213.90, b=1215.40, cx=940, freeze=4.05, zoom_freeze=True, pip=(620, 1400, 420, 2.55, "pop"),
         audio=[("a0", 1213.90, 1215.95, 0, 0.0), ("a0", 1216.25, 1219.30, 0, 2.50)]),
    # selva escura, calma: webcam pequena no canto vazio de cima, entrada suave
    dict(id="m1", kind="jogo", a=1281.85, b=1284.70, cx=1440, top=True, pip=(40, 300, 300, 0.30, "fade"),
         audio=[("a0", 1281.85, 1284.70), ("a2", 1281.85, 1284.70, 6)]),
    # torre caindo em luta: sem webcam
    dict(id="t1", kind="jogo", a=1291.75, b=1293.40, cx=900, audio=[("a0", 1291.75, 1293.40)]),
    # desabafo do Bruno: webcam sobre itens/ouro do HUD (a barra de vida e as habilidades ficam livres)
    dict(id="d1", kind="jogo", a=1305.05, b=1309.60, cx=950, pip=(640, 1440, 400, 0.0, "pop"), audio=[("a0", 1305.05, 1309.60)]),
    # discurso do Rito: o Bruno escutando no mesmo lugar (sem transição sem motivo)
    dict(id="r1", kind="jogo", a=1310.85, b=1317.40, cx=1350, top=True, pip=(640, 1440, 400, 0.0, "segue"), audio=[("a0", 1310.85, 1317.40)]),
    # a janelinha CRESCE até a tela cheia (0,2 s) e a pausa em câmera lenta continua
    dict(id="p0a", kind="cresce", a=1316.75, b=1316.83, speed=0.4, de=(640, 1440, 400), para="cheia", fundo=("r1", 1317.38),
         audio=[("a2", 1317.40, 1319.15, -14)]),
    dict(id="p0b", kind="cam", a=1316.83, b=1317.45, crop="cheia", speed=0.4, audio=[]),
    dict(id="p1", kind="cam", a=1317.45, b=1319.70, crop="cheia", audio=[("a0", 1317.45, 1319.70)]),
    dict(id="p2", kind="cam", a=1319.70, b=1320.30, crop="cheia", audio=[]),
    # Barão: andando, calmo; o Bruno escuta pequeno no canto livre de baixo (este corte não tem HUD)
    dict(id="b1", kind="jogo", a=1653.30, b=1658.90, cx=1150, top=True, pip=(40, 1500, 320, 1.10, "pop"), audio=[("a0", 1653.30, 1658.90)]),
    # "meio difícil": a loja tampa o jogo → a janelinha cresce para o close
    dict(id="b2a", kind="cresce", a=1661.95, b=1662.13, de=(40, 1500, 320), para="close", fundo=("b1", 1658.88),
         audio=[("a0", 1661.95, 1664.00, 5)]),
    dict(id="b2b", kind="cam", a=1662.13, b=1664.00, crop="close", audio=[]),
    # Nexus: sem webcam
    dict(id="n0", kind="jogo", a=1729.95, b=1730.20, cx=1170, top=True, audio=[("a0", 1729.95, 1730.20)]),
    dict(id="n1", kind="jogo", a=1730.20, b=1731.00, cx=1170, top=True, speed=0.5, audio=[("a0lento", 1730.20, 1731.00, -8)]),
    dict(id="n2", kind="cartaz", a=1731.00, b=1732.60, audio=[("a0", 1731.00, 1732.60)]),
    # arremate: o rosto real do Bruno salta sob a DERROTA enquanto o Rito fala (a fala veio 14 s depois da derrota)
    dict(id="f1", kind="cartaz", a=1746.35, b=1749.35, frame=1732.60, pip=(340, 1300, 400, 0.10, "pop"), audio=[("a0", 1746.35, 1749.35)]),
]
t = 0.0
for S in SEGS:
    S.setdefault("speed", 1.0)
    S["dur"] = round((S["b"] - S["a"]) / S["speed"] + S.get("freeze", 0), 3)
    S["t0"] = round(t, 3)
    t += S["dur"]
TOTAL = round(t, 3)
SEG = {S["id"]: S for S in SEGS}
SEG["h2"] = dict(a=1216.25, t0=2.50, speed=1.0)
SEG["p0"] = dict(a=1316.75, t0=SEG["p0a"]["t0"], speed=0.4)
SEG["b2"] = dict(a=1661.95, t0=SEG["b2a"]["t0"], speed=1.0)


def T(sid, src):
    S = SEG[sid]
    return S["t0"] + (src - S["a"]) / S["speed"]


T_MORTE = SEG["h1"]["t0"] + (SEG["h1"]["b"] - SEG["h1"]["a"])
T_TORRE = T("t1", 1292.2)
T_NEXUS = T("n1", 1730.5)
ROLA = [SEG["b1"]["t0"] + 0.25 + 0.15 * k for k in range(5)]

# ------------------------------------------------------------------ legendas: blocos curtos, destaque semântico, animação só no que importa
# (quem, seg, texto, ini, fim, anima)   {V}=VIRAR/UNIÃO (destaque do Rito)  {A}=destaque do Bruno
FALAS = [
    ("rito", "h1", "Fica tranquilo,", 1214.70, 1215.95, False),
    ("rito", "h2", "a gente consegue", 1216.30, 1217.05, False),
    ("rito", "h2", "recuperar o espaço", 1217.05, 1218.05, False),
    ("rito", "h2", "e {V}VIRAR{/}", 1218.05, 1218.65, True),
    ("rito", "h2", "a partida.", 1218.65, 1219.30, False),
    ("mf", "m1", "Estou com um bom pressentimento", 1282.00, 1283.75, False),
    ("mf", "m1", "quanto a isso.", 1283.75, 1284.70, False),
    ("bruno", "d1", "É muito {A}DIFÍCIL{/}", 1305.10, 1307.55, True),
    ("bruno", "d1", "jogar LoL,", 1307.55, 1308.45, False),
    ("bruno", "d1", "meu Deus.", 1308.45, 1309.60, False),
    ("rito", "r1", "LoL tem dessas, cara.", 1311.00, 1312.80, False),
    ("rito", "r1", "A partida tá dura,", 1312.85, 1314.10, False),
    ("rito", "r1", "mas a {V}UNIÃO{/}", 1314.15, 1314.85, True),
    ("rito", "r1", "do nosso time", 1314.85, 1315.55, False),
    ("rito", "r1", "vai fazer a gente", 1315.55, 1316.55, False),
    ("rito", "r1", "reverter isso.", 1316.55, 1317.40, False),
    ("punch", "p1", "MAS O TIME", 1317.48, 1318.10, True),
    ("punch", "p1", "NÃO TEM", 1318.10, 1318.50, True),
    ("punch", "p1", "{A}UNIÃO,{/}", 1318.50, 1319.20, True),
    ("punch", "p1", "RITO.", 1319.20, 1319.75, True),
    ("rito", "b1", "O time inimigo", 1653.50, 1654.95, False),
    ("rito", "b1", "pegou o Barão,", 1654.95, 1656.05, False),
    ("rito", "b1", "mas a gente ainda", 1656.05, 1656.95, False),
    ("rito", "b1", "pode defender", 1656.95, 1657.85, False),
    ("rito", "b1", "e {V}VIRAR{/}", 1657.85, 1658.35, True),
    ("rito", "b1", "esse jogo.", 1658.35, 1658.90, False),
    ("close", "b2", "Meio difícil, hein?", 1662.00, 1663.30, False),
    ("close", "b2", "Mas vamos tentar.", 1663.30, 1664.00, False),
    ("final", "f1", "buscar uma boa luta", 1746.35, 1747.65, False),
    ("final", "f1", "pra {V}VIRAR{/}", 1747.65, 1748.20, True),
    ("final", "f1", "o jogo,", 1748.20, 1748.65, False),
    ("final", "f1", "galera.", 1748.65, 1749.35, False),
]

# posições das legendas por modo (y do centro)
if DIN:
    POS = dict(rito=560, rito_h=1180, bruno=1300, mf=760, punch=1460, close=1560, final=1190, placar_y=230)
else:
    POS = dict(rito=900, rito_h=1180, bruno=1540, mf=1100, punch=1540, close=1540, final=1500, placar_y=700)


# ------------------------------------------------------------------ utilitários
def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit(f"falhou: {' '.join(map(str, cmd))[:700]}\n{r.stderr[-3000:]}")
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


def mascaras(lado, raio=44, borda=6):
    m, b = COMUM / f"mask{lado}.png", COMUM / f"borda{lado}.png"
    if not m.exists():
        im = Image.new("L", (lado, lado), 0)
        ImageDraw.Draw(im).rounded_rectangle([0, 0, lado - 1, lado - 1], raio, fill=255)
        im.save(m)
        bb = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
        ImageDraw.Draw(bb).rounded_rectangle([0, 0, lado - 1, lado - 1], raio, outline=(255, 255, 255, 235), width=borda)
        bb.save(b)
    return m, b


# cortes
def corte_jogo(S, larg=1080, alt=1920):
    """corte do jogo na proporção larg:alt; usa só a área acima do HUD (y<860) quando top=True ou quando a proporção pede"""
    if DIN:
        w, h = (484, 860) if S.get("top") else (607, 1080)
    else:                                   # estática: painel 1080x1280 (0,844) sempre acima do HUD (a webcam do OBS fica de fora)
        w, h = 726, 860
    x0 = int(min(max(S["cx"] - w / 2, 0), 1920 - w))
    return f"crop={w}:{h}:{x0}:0,scale={larg}:{alt}:flags=lanczos,unsharp=5:5:0.45"


CAM_CROP = {"cheia": "crop=608:1080:576:0", "close": "crop=486:864:637:168"}
CAM_QUAD = {"cheia": "crop=608:608:576:296", "close": "crop=486:486:637:357"}     # quadrado com a mesma escala do corte final
QUAD_Y = {"cheia": 526, "close": 420}                                              # onde o quadrado coincide com o corte cheio
CAM_TOPO = "crop=1012:600:374:290,scale=1080:640:flags=lanczos"                   # estática (como a V1)
# DERROTA: 640x1080 a partir de x=610 (asas 600-1320; borda direita 1250 = antes da webcam do OBS)
CARTAZ_FG_DIN = "crop=640:1080:610:0,scale=1080:1822:flags=lanczos"
CARTAZ_FG_EST = "crop=726:860:600:0,scale=1080:1280:flags=lanczos"
CARTAZ_BG = "crop=484:860:723:0,scale=1080:1920,boxblur=28:2,eq=brightness=-0.10:saturation=0.9"


def pip_filtro(i_cam, i_m, i_b, x, y, lado, ini, entrada, dur, rotulo="pip"):
    """janela arredondada; 'pop' = salta com leve overshoot (0,2 s), 'fade' = aparece suave (0,3 s), 'segue' = já está lá"""
    f = (f"[{i_cam}:v]{CAM_QUAD['cheia']},scale={lado}:{lado}:flags=lanczos,format=rgba[pc];[{i_m}:v]format=gray,scale={lado}:{lado}[pm];"
         f"[pc][pm]alphamerge[pa];[pa][{i_b}:v]overlay=0:0:format=auto")
    if entrada == "pop":
        k = f"if(lt(t-{ini},0),0.01,if(lt(t-{ini},0.12),0.3+0.85*(t-{ini})/0.12,if(lt(t-{ini},0.2),1.15-0.15*(t-{ini}-0.12)/0.08,1)))"
        f += f",scale=w='max(2,{lado}*{k})':h=-1:eval=frame"
        pos = f"x='{x}+{lado}/2-overlay_w/2':y='{y}+{lado}/2-overlay_h/2'"
    elif entrada == "fade":
        f += f",fade=t=in:st={ini}:d=0.3:alpha=1"
        pos = f"x={x}:y={y}"
    else:
        pos = f"x={x}:y={y}"
    f += f",trim=duration={dur:.3f}[{rotulo}]"
    return f, pos, ini


def quadro(src, nome):
    png = COMUM / f"q_{nome}_{src:.2f}.png"
    if not png.exists():
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{src:.3f}", "-i", V, "-frames:v", "1", png])
    return png


# ------------------------------------------------------------------ render dinâmico
def render_din(S):
    dest = TMP / f"{S['id']}.mp4"
    if dest.exists():
        return dest
    a, d, dur, sp = S["a"], S["b"] - S["a"], S["dur"], S["speed"]
    vel = f",setpts=PTS/{sp}" if sp != 1 else ""
    ins, f = [], ""
    if S["kind"] == "jogo":
        ins = ["-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", V]
        f = f"[0:v]{corte_jogo(S)}{vel},fps={FPS}"
        if S.get("freeze"):
            f += f",tpad=stop_mode=clone:stop_duration={S['freeze']}"
            if S.get("zoom_freeze"):
                z = f"if(lt(t,{d}),1,if(lt(t,{d + 0.1}),1+1.2*(t-{d}),1.12+0.03*(t-{d + 0.1})))"
                f += f",scale=w='1080*{z}':h=-2:eval=frame,crop=1080:1920"
        f += "[g]"
    elif S["kind"] == "cam":
        ins = ["-ss", f"{a + CAM:.3f}", "-t", f"{d:.3f}", "-i", C]
        f = f"[0:v]{CAM_CROP[S['crop']]},scale=1080:1920:flags=lanczos{vel},fps={FPS}[g]"
    elif S["kind"] == "cresce":   # quadro parado do jogo + janela que cresce até coincidir com o corte de webcam cheia
        fs, fsrc = S["fundo"]
        png = quadro(fsrc, fs)
        x0, y0, l0 = S["de"]
        alvo = S["para"]
        y1 = QUAD_Y[alvo]
        k = f"min(1,t/{dur})"
        ins = ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", png, "-ss", f"{a + CAM:.3f}", "-t", f"{d:.3f}", "-i", C]
        f = (f"[0:v]{corte_jogo(SEG[fs])},eq=brightness=-0.15,fps={FPS}[bg];"
             f"[1:v]{CAM_QUAD[alvo]},scale=1080:1080:flags=lanczos{vel},fps={FPS},"
             f"scale=w='{l0}+(1080-{l0})*{k}':h=-1:eval=frame[cq];"
             f"[bg][cq]overlay=x='{x0}+(0-{x0})*{k}':y='{y0}+({y1}-{y0})*{k}':eval=frame[g]")
    else:  # cartaz
        if S.get("frame"):
            ins = ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", quadro(S["frame"], "cartaz")]
        else:
            ins = ["-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", V]
        f = f"[0:v]split[s0][s1];[s0]{CARTAZ_BG}[bg];[s1]{CARTAZ_FG_DIN}[fg];[bg][fg]overlay=0:0,fps={FPS}[g]"
    if S.get("pip"):
        x, y, lado, ini, entrada = S["pip"]
        m, b = mascaras(lado)
        n = len([i for i in ins if i == "-i"])
        ins += ["-ss", f"{a + CAM:.3f}", "-t", f"{dur:.3f}", "-i", C, "-loop", "1", "-i", m, "-loop", "1", "-i", b]
        pf, pos, ini = pip_filtro(n, n + 1, n + 2, x, y, lado, ini, entrada, dur)
        f += f";{pf};[g][pip]overlay={pos}:eval=frame:enable='gte(t,{ini})'[v]"
    else:
        f += ";[g]null[v]"
    run(["ffmpeg", "-hide_banner", "-y", *ins, "-filter_complex", f, "-map", "[v]", "-an", *ENC, "-t", f"{dur:.3f}", dest])
    return dest


# ------------------------------------------------------------------ render estático (controle): webcam fixa no topo, jogo 1080x1280 embaixo
FONTE_EST = {  # para os segmentos de webcam, qual imagem de jogo fica embaixo (mesmo instante real, ou quadro parado)
    "p0a": ("frame", 1317.38, "r1"), "p0b": ("frame", 1317.38, "r1"), "p1": ("vivo", 1317.45, "r1"), "p2": ("vivo", 1319.70, "r1"),
    "b2a": ("vivo", 1661.95, "b1"), "b2b": ("vivo", 1662.13, "b1"),
}


def render_est(S):
    dest = TMP / f"{S['id']}.mp4"
    if dest.exists():
        return dest
    a, d, dur, sp = S["a"], S["b"] - S["a"], S["dur"], S["speed"]
    vel = f",setpts=PTS/{sp}" if sp != 1 else ""
    if S["kind"] == "jogo":
        ins = ["-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", V, "-ss", f"{a + CAM:.3f}", "-t", f"{dur:.3f}", "-i", C]
        f = f"[0:v]{corte_jogo(S, 1080, 1280)}{vel},fps={FPS}"
        if S.get("freeze"):
            f += f",tpad=stop_mode=clone:stop_duration={S['freeze']}"
            if S.get("zoom_freeze"):
                z = f"if(lt(t,{d}),1,if(lt(t,{d + 0.1}),1+1.2*(t-{d}),1.12+0.03*(t-{d + 0.1})))"
                f += f",scale=w='1080*{z}':h=-2:eval=frame,crop=1080:1280"
        f += f"[g];[1:v]{CAM_TOPO},fps={FPS}[c]"
    elif S["kind"] in ("cam", "cresce"):
        tipo, gsrc, ref = FONTE_EST[S["id"]]
        if tipo == "frame":
            g_in = ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", quadro(gsrc, ref)]
        else:
            g_in = ["-ss", f"{gsrc:.3f}", "-t", f"{dur:.3f}", "-i", V]
        ins = g_in + ["-ss", f"{a + CAM:.3f}", "-t", f"{d:.3f}", "-i", C]
        f = f"[0:v]{corte_jogo(SEG[ref], 1080, 1280)},fps={FPS}[g];[1:v]{CAM_TOPO}{vel},fps={FPS}[c]"
    else:  # cartaz: DERROTA embaixo, webcam real em cima
        if S.get("frame"):
            g_in = ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", quadro(S["frame"], "cartaz")]
        else:
            g_in = ["-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", V]
        ins = g_in + ["-ss", f"{a + CAM:.3f}", "-t", f"{dur:.3f}", "-i", C]
        f = f"[0:v]{CARTAZ_FG_EST},fps={FPS}[g];[1:v]{CAM_TOPO},fps={FPS}[c]"
    f += ";[c][g]vstack=2[v]"
    run(["ffmpeg", "-hide_banner", "-y", *ins, "-filter_complex", f, "-map", "[v]", "-an", *ENC, "-t", f"{dur:.3f}", dest])
    return dest


# ------------------------------------------------------------------ áudio (igual nas duas versões)
def extrair(tipo, a, b):
    faixa = {"a0": 0, "a0lento": 0, "a1": 1, "a2": 2}[tipo]
    p = COMUM / f"{tipo}_{a:.2f}_{b:.2f}.wav"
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
    p = COMUM / "musica_bruta.wav"
    if not p.exists():
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{M0}", "-t", f"{TOTAL + 2}", "-i", MUSICA, "-ac", "2", "-ar", str(SR), p])
    m = ler_wav(p)
    m = np.pad(m, ((0, max(0, n - len(m))), (0, 0)))[:n].copy()
    # morte: a música ABAFA (como o som do LoL quando você morre) e fica baixinha sob o resto da frase do Rito
    abaf = sosfilt(butter(4, 380, "low", fs=SR, output="sos"), m, axis=0).astype(np.float32) * 1.5
    i0, i1 = int(SR * T_MORTE), int(SR * SEG["m1"]["t0"])
    xf = int(SR * 0.06)
    w = np.zeros(n, np.float32)
    w[i0:i1] = 1
    w[i0:i0 + xf] = np.linspace(0, 1, xf)
    m = m * (1 - w[:, None]) + abaf * w[:, None]
    base = db(-15)
    r1, p0a, b1, n0, f1, m1 = (SEG[k]["t0"] for k in ("r1", "p0a", "b1", "n0", "f1", "m1"))
    g = env([(0, base * 1.8), (0.72, base * 1.8), (1.0, base), (T_MORTE, base), (T_MORTE + 0.08, base * 0.75),
             (m1 - 0.35, base * 0.75), (m1, 0), (T_TORRE - 0.01, 0), (T_TORRE, base),
             (r1, base), (p0a - 0.05, base * 2.0), (p0a, 0), (b1, 0), (b1 + 0.12, base), (n0 - 0.25, base), (n0, 0),
             (f1, 0), (f1 + 0.03, base * 1.35), (TOTAL - 0.01, base * 1.35), (TOTAL, 0)], n)
    duck = np.ones(n, np.float32)
    for quem, sid, _, s0, s1, _a in FALAS:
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

    tt = np.arange(int(SR * 0.4)) / SR                               # baque grave no freeze da morte
    f = 75 * np.exp(-tt * 3) + 38
    por(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9) * np.minimum(1, tt * 300), T_MORTE, 0.6)
    tt = np.arange(int(SR * 0.24)) / SR                              # "bonk" 2 -> 3
    f = np.where(tt < 0.09, 620.0, 415.0)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.7 + np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25
    x *= np.where(tt < 0.09, np.exp(-16 * tt), np.exp(-13 * (tt - 0.09))) * np.minimum(1, tt * 400)
    por(sosfilt(butter(2, 2600, "low", fs=SR, output="sos"), x), T_TORRE, 0.45)
    tt = np.arange(int(SR * 0.04)) / SR                              # tiques 3 -> 8
    tk = np.sin(2 * np.pi * 1850 * tt) * np.exp(-tt * 120)
    for k, t_ in enumerate(ROLA):
        por(tk, t_, 0.22 + 0.03 * k)
    tt = np.arange(int(SR * 0.08)) / SR                              # "pop" curto quando a webcam salta (só no dinâmico)
    pp = np.sin(2 * np.pi * np.cumsum(500 + 900 * (tt / 0.08)) / SR) * np.exp(-tt * 40)
    if DIN:
        for S in SEGS:
            if S.get("pip") and S["pip"][4] == "pop":
                por(pp, S["t0"] + S["pip"][3], 0.12)
    return np.stack([s, s], axis=1)


def montar_audio():
    n = int(SR * TOTAL)
    mix = trilha_dialogo(n) + trilha_musica(n) + synth_sfx(n)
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
    return (txt.replace("{V}", r"{\c&HFFFFFF&\3c&H6A3A00&\fscx112\fscy112}").replace("{A}", r"{\c&H4AD8FF&\fscx110\fscy110}")
            .replace("{/}", base + r"{\fscx100\fscy100}"))


def gerar_ass():
    L = ["[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\nScaledBorderAndShadow: yes\n",
         "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
         "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding"]
    estilos = [("Bruno", 100, "&H00FFFFFF", "&H00000000", 0, 1, 8, 3), ("Rito", 96, "&H00D2E34F", "&H00301800", 0, 1, 8, 3),
               ("Chip", 42, "&H00D2E34F", "&H00301800", 0, 1, 5, 0), ("MF", 84, "&H004AC8F5", "&H00000000", -1, 1, 8, 3),
               ("ChipMF", 42, "&H004AC8F5", "&H00000000", 0, 1, 5, 0), ("Punch", 150, "&H00FFFFFF", "&H00000000", 0, 1, 11, 4),
               ("PlacarL", 60, "&H00FFFFFF", "&H00000000", 0, 3, 12, 0)]
    for nome, tam, cor, oc, it, bs, out, sh in estilos:
        back, ocf = ("&H99000000", "&H99000000") if bs == 3 else ("&H90000000", oc)
        L.append(f"Style: {nome},Anton,{tam},{cor},&H000000FF,{ocf},{back},0,{it},0,0,100,100,1,0,{bs},{out},{sh},5,50,50,0,1")
    L.append("\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text")
    pop = r"{\fscx78\fscy78\t(0,100,\fscx106\fscy106)\t(100,170,\fscx100\fscy100)}"
    entra = r"{\fad(40,0)}"

    def ev(a, b, st, txt, layer=1):
        L.append(f"Dialogue: {layer},{ts(a)},{ts(b)},{st},,0,0,0,,{txt}")

    for quem, sid, txt, s0, s1, anima in FALAS:
        a, b = T(sid, s0), T(sid, s1)
        an = pop if anima else entra
        if quem == "rito":
            y = POS["rito_h"] if sid in ("h1", "h2") else POS["rito"]
            ev(a, b, "Rito", rf"{{\pos(540,{y})}}" + an + marcar(txt, r"{\c&HD2E34F&\3c&H301800&}"))
        elif quem == "bruno":
            ev(a, b, "Bruno", rf"{{\pos(540,{POS['bruno']})}}" + an + marcar(txt, r"{\c&HFFFFFF&}"))
        elif quem == "mf":
            ev(a, b, "MF", rf"{{\pos(540,{POS['mf']})}}" + an + txt)
        elif quem == "punch":
            ev(a, b, "Punch", rf"{{\pos(540,{POS['punch']})}}" + an + marcar(txt, r"{\c&HFFFFFF&}"))
        elif quem == "close":
            ev(a, b, "Bruno", rf"{{\pos(540,{POS['close']})}}" + an + txt)
        else:
            ev(a, b, "Rito", rf"{{\pos(540,{POS['final']})}}" + an + marcar(txt, r"{\c&HD2E34F&\3c&H301800&}"))
    # quem fala: rótulo do Rito uma vez (gancho); rótulo da MF na fala dela
    ev(T("h1", 1214.70), SEG["m1"]["t0"], "Chip", rf"{{\pos(540,{POS['rito_h'] - 95})\fad(80,120)}}RITO · COACH DE IA")
    ev(T("m1", 1282.0), T("m1", 1284.7), "ChipMF", rf"{{\pos(540,{POS['mf'] - 90})\fad(80,80)}}MISS FORTUNE")
    # contador: aparece só nas mudanças (2→3, 3→8, 11+NEXUS) e no arremate; "OTIMISMO 100%" nunca muda
    yb = POS["placar_y"]
    janelas = [
        (SEG["t1"]["t0"], T_TORRE + 1.6, [(SEG["t1"]["t0"], "2"), (T_TORRE, "3")]),
        (SEG["b1"]["t0"], ROLA[-1] + 1.4, [(SEG["b1"]["t0"], "3")] + [(t_, str(4 + k)) for k, t_ in enumerate(ROLA)]),
        (T_NEXUS, TOTAL, [(T_NEXUS, r"11{\fscx70\fscy70\c&H4AD8FF&} + NEXUS")]),
    ]
    for j0, j1, valores in janelas:
        cortes = sorted({j0, j1, *[t_ for t_, _ in valores]})
        for a, b in zip(cortes, cortes[1:]):
            atual = [val for t_, val in valores if t_ <= a + 1e-6][-1]
            muda = any(abs(t_ - a) < 1e-6 for t_, _ in valores[1:]) or (a == j0 and len(valores) == 1)
            fx = r"\t(0,60,\fscx150\fscy150\c&HFFFFFF&)\t(60,260,\fscx100\fscy100\c&H3C3CFF&)" if muda else ""
            fade_ent = r"\fad(120,0)" if a == j0 else ""
            fade_sai = r"\fad(0,180)" if (b == j1 and j1 < TOTAL) else ""
            ev(a, b, "PlacarL", rf"{{\an9\pos(1045,{yb}){fade_ent}{fade_sai}}}TORRES PERDIDAS {{\fs96\c&H3C3CFF&{fx}}}{atual}", 3)
        # a linha que nunca muda
        pulso = r"\t(0,140,\fscx118\fscy118)\t(140,380,\fscx100\fscy100)"
        partes = [(j0, j1, "")]
        if j1 >= TOTAL:                     # no arremate, o 100% pulsa no "galera."
            tg = T("f1", 1748.65)
            partes = [(j0, tg, ""), (tg, TOTAL, pulso)]
        for a, b, fx in partes:
            fe = r"\fad(120,0)" if a == j0 else ""
            fs = r"\fad(0,180)" if (b == j1 and j1 < TOTAL) else ""
            ev(a, b, "PlacarL", rf"{{\an9\pos(1045,{yb + 104}){fe}{fs}{fx}}}OTIMISMO DO RITO {{\c&HD2E34F&}}100%", 3)
    (TMP / "textos.ass").write_text("\n".join(L) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ principal
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    TMP.mkdir(parents=True, exist_ok=True)
    COMUM.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"[{MODO}] total {TOTAL:.2f} s | morte {T_MORTE:.2f} | torre {T_TORRE:.2f} | nexus {T_NEXUS:.2f}")
    for S in SEGS:
        print(f"  {S['id']:4} {S['t0']:6.2f}-{S['t0'] + S['dur']:6.2f}  {S['kind']:6} {S['a']:.2f}-{S['b']:.2f} x{S['speed']}  pip={S.get('pip')}")
    if "--plano" in sys.argv:
        return
    rend = render_din if DIN else render_est
    segs = [rend(S) for S in SEGS]
    lista = TMP / "lista.txt"
    lista.write_text("".join(f"file '{p.as_posix()}'\n" for p in segs), encoding="utf-8")
    bruto = TMP / "video_bruto.mp4"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", bruto])
    audio = montar_audio()
    gerar_ass()
    ass = (TMP / "textos.ass").as_posix().replace(":", "\\:")
    fd = FONTES.as_posix().replace(":", "\\:")
    dest = OUT / f"amostra_rito_v2_1_{MODO}.mp4"
    run(["ffmpeg", "-hide_banner", "-y", "-i", bruto, "-i", audio, "-filter_complex", f"[0:v]subtitles='{ass}':fontsdir='{fd}'[v]",
         "-map", "[v]", "-map", "1:a", *ENC, "-c:a", "aac", "-b:a", "256k", "-t", f"{TOTAL:.3f}", "-movflags", "+faststart", dest])
    leve = OUT / f"celular_v2_1_{MODO}.mp4"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", dest, "-vf", "scale=720:1280", "-c:v", "libx264", "-crf", "26",
         "-preset", "medium", "-c:a", "aac", "-b:a", "128k", leve])
    print(dest, leve)


if __name__ == "__main__":
    main()
