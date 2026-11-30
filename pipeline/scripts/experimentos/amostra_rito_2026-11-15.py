"""Amostra de direção criativa (15/11): "O Rito é otimista demais", Short vertical de ~44 s da gravação de 14/11 16:18.
Segue o roteiro em saida/amostra_direcao_2026-11-15/ROTEIRO.md. Só gera arquivos novos em:
  saida/amostra_direcao_2026-11-15/   e   trabalho/amostra_direcao_2026-11-15/
Não altera nada do pipeline, não publica. Sem mídia de terceiros: música da Biblioteca de Áudio do YouTube (assets/music/LICENCAS.md),
SFX sintetizados aqui, o resto é a gravação do Bruno (vídeo, CAM, voz, jogo e a voz do app Rito).
Uso: python scripts/amostra_rito_2026-11-15.py [--plano]
"""
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import sfx_din  # noqa: E402

V = RAIZ / "entrada" / "2026-11-14 16-18-11.mp4"
C = RAIZ / "entrada" / "CAM_2026-11-14_16-18-11.mp4"
CAM_ATRASO = -0.10            # medido por correlação de movimento: a CAM está 0,10 s adiantada (ler CAM em t-0,10)
MUSICA = RAIZ / "assets" / "music" / "acao_Like_That__Anno_Domini_Beats.mp3"
M0 = 20.0                     # ponto da faixa onde a amostra começa
FONTES = RAIZ / "assets" / "fonts"
OUT = RAIZ / "saida" / "amostra_direcao_2026-11-15"
TMP = RAIZ / "trabalho" / "amostra_direcao_2026-11-15"
SR = 48000
FPS = 60

# ---------------------------------------------------------------- batidas (tempos da gravação)
BEATS = [
    dict(id="b1", a=1180.00, b=1186.70, lay="padrao"),
    dict(id="b3", a=1214.55, b=1219.30, lay="padrao"),
    dict(id="b4a", a=1281.80, b=1284.80, lay="padrao"),
    dict(id="b4b", a=1291.60, b=1293.40, lay="padrao"),
    dict(id="b5a", a=1305.00, b=1309.60, lay="padrao"),
    dict(id="b5b", a=1310.80, b=1317.45, lay="padrao"),
    dict(id="b5c", a=1317.45, b=1319.70, lay="cam_cheia", hold=0.5),
    dict(id="b6a", a=1653.30, b=1658.90, lay="padrao"),
    dict(id="b6b", a=1661.90, b=1664.00, lay="cam_cheia", hold=0.0),   # loja aberta na tela: o rosto conta mais (eco da punchline)
    dict(id="b7", a=1730.10, b=1733.00, lay="padrao"),
    dict(id="b8", a=1746.35, b=1749.45, lay="congelado", frame=1732.6, hold=0.6),
]
t = 0.0
for B in BEATS:
    B["d"] = round(B["b"] - B["a"], 3)
    B["dur"] = round(B["d"] + B.get("hold", 0), 3)
    B["t0"] = round(t, 3)
    t += B["dur"]
TOTAL = round(t, 3)
POR_ID = {B["id"]: B for B in BEATS}


def T(beat, src):
    """tempo da gravação dentro da batida -> tempo na amostra"""
    B = POR_ID[beat]
    return B["t0"] + (src - B["a"])


# ---------------------------------------------------------------- falas (texto conferido: Whisper medium + log do app para o Rito)
# (quem, batida, texto, ini_src, fim_src)
FALAS = [
    ("rito", "b1", "Eles levaram nossa torre do top,", 1180.00, 1182.45),
    ("rito", "b1", "mas ainda dá pra recuperar", 1182.45, 1183.95),
    ("rito", "b1", "e {V}virar{/} essa partida.", 1183.95, 1184.60),
    ("bruno", "b1", "Não, ele levou a nossa torre do {A}bot{/}.", 1184.60, 1186.70),
    ("rito", "b3", "Fica tranquilo,", 1214.60, 1216.20),
    ("rito", "b3", "a gente consegue recuperar o espaço", 1216.25, 1218.05),
    ("rito", "b3", "e {V}virar{/} a partida.", 1218.05, 1219.30),
    ("mf", "b4a", "Estou com um bom pressentimento quanto a isso.", 1282.00, 1284.80),
    ("bruno", "b5a", "É muito {A}difícil{/} jogar LoL,", 1305.10, 1308.45),
    ("bruno", "b5a", "meu Deus.", 1308.45, 1309.60),
    ("rito", "b5b", "LoL tem dessas, cara.", 1311.00, 1312.80),
    ("rito", "b5b", "A partida tá dura,", 1312.85, 1314.10),
    ("rito", "b5b", "mas a {V}união{/} do nosso time", 1314.15, 1315.55),
    ("rito", "b5b", "vai fazer a gente reverter isso.", 1315.55, 1317.45),
    ("punch", "b5c", "MAS O TIME NÃO\\NTEM UNIÃO, RITO.", 1317.48, 1320.20),
    ("rito", "b6a", "O time inimigo pegou o Barão,", 1653.50, 1656.05),
    ("rito", "b6a", "mas a gente ainda pode defender", 1656.05, 1657.75),
    ("rito", "b6a", "e {V}virar{/} esse jogo.", 1657.75, 1658.90),
    ("bruno", "b6b", "Meio difícil, hein?", 1662.00, 1663.30),
    ("bruno", "b6b", "Mas vamos tentar.", 1663.30, 1664.00),
    ("rito", "b8", "buscar uma boa luta", 1746.35, 1747.65),
    ("rito", "b8", "pra {V}virar{/} o jogo, galera.", 1747.65, 1750.05),
]
# placar: TORRES PERDIDAS (Riot: torres aliadas destruídas até o instante) — (tempo na amostra, valor)
TORRES_RIOT = [1157.7, 1172.6, 1292.2, 1326.7, 1397.9, 1476.8, 1487.9, 1509.4, 1691.7, 1716.3, 1720.0]


def torres_ate(src):
    return sum(1 for x in TORRES_RIOT if x <= src)


PLACAR = [(0.0, torres_ate(1180.0)), (T("b4b", 1292.2), torres_ate(1292.3)), (BEATS[7]["t0"] + 0.15, torres_ate(1653.3)),
          (T("b7", 1730.5), torres_ate(1730.5))]
assert [v for _, v in PLACAR] == [2, 3, 8, 11], PLACAR
MORTE_B3 = T("b3", 1216.30)          # Riot: Miss Fortune morta pelo Vladimir em 1216,3
NEXUS = T("b7", 1730.50)


# ---------------------------------------------------------------- utilitários
def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit(f"falhou: {' '.join(map(str, cmd))[:400]}\n{r.stderr[-2500:]}")
    return r


def ler_wav(p):
    w = wave.open(str(p))
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return x.reshape(-1, w.getnchannels())


def gravar_wav(p, x):
    x = np.clip(x, -1, 1)
    w = wave.open(str(p), "wb")
    w.setnchannels(x.shape[1])
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((x * 32767).astype(np.int16).tobytes())
    w.close()


def db(v):
    return 10 ** (v / 20)


# ---------------------------------------------------------------- vídeo
CAM_TOP = "crop=1012:600:374:290,scale=1080:640:flags=lanczos"
JOGO = "crop=1080:860:420:0"
FAIXA = "crop=1080:860:420:0,crop=1080:420:0:220,boxblur=24:2,eq=brightness=-0.32:saturation=0.6"
ENC = ["-c:v", "h264_nvenc", "-preset", "p5", "-cq", "18", "-pix_fmt", "yuv420p", "-r", str(FPS)]


def render_beat(B):
    dest = TMP / f"{B['id']}.mp4"
    if dest.exists():
        return dest
    a, d, dur = B["a"], B["d"], B["dur"]
    if B["lay"] in ("padrao", "padrao_blur"):
        jogo = JOGO + (",boxblur=18:2,eq=brightness=-0.18" if B["lay"] == "padrao_blur" else "")
        cmd = ["ffmpeg", "-hide_banner", "-y", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", str(V),
               "-ss", f"{a + CAM_ATRASO:.3f}", "-t", f"{d:.3f}", "-i", str(C),
               "-filter_complex", f"[0:v]split[g0][g1];[g0]{jogo}[g];[g1]{FAIXA}[f];[1:v]{CAM_TOP}[c];"
                                  f"[c][g][f]vstack=3,fps={FPS},format=yuv420p[v]",
               "-map", "[v]", "-an", *ENC, str(dest)]
    elif B["lay"] == "cam_cheia":
        cmd = ["ffmpeg", "-hide_banner", "-y", "-ss", f"{a + CAM_ATRASO:.3f}", "-t", f"{d:.3f}", "-i", str(C),
               "-filter_complex", f"[0:v]crop=608:1080:576:0,scale=1080:1920:flags=lanczos,fps={FPS},"
                                  f"tpad=stop_mode=clone:stop_duration={B['hold']},format=yuv420p[v]",
               "-map", "[v]", "-an", *ENC, str(dest)]
    else:  # congelado: jogo parado no quadro da DERROTA, webcam real no instante da fala
        png = TMP / f"{B['id']}_quadro.png"
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{B['frame']:.3f}", "-i", str(V), "-frames:v", "1", str(png)])
        z = f"1080*(1+0.07*t/{dur})"
        cmd = ["ffmpeg", "-hide_banner", "-y", "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(png),
               "-ss", f"{a + CAM_ATRASO:.3f}", "-t", f"{dur:.3f}", "-i", str(C),
               "-filter_complex", f"[0:v]split[g0][g1];[g0]{JOGO},scale=w='{z}':h=-2:eval=frame,crop=1080:860[g];"
                                  f"[g1]{FAIXA}[f];[1:v]{CAM_TOP}[c];[c][g][f]vstack=3,fps={FPS},format=yuv420p[v]",
               "-map", "[v]", "-an", *ENC, "-t", f"{dur:.3f}", str(dest)]
    run(cmd)
    return dest


# ---------------------------------------------------------------- áudio
def extrair(a, d, faixa):
    p = TMP / f"a{faixa}_{a:.2f}_{d:.2f}.wav"
    if not p.exists():
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", str(V),
             "-map", f"0:a:{faixa}", "-ac", "2", "-ar", str(SR), str(p)])
    return ler_wav(p)


def fade(x, ms=6):
    n = int(SR * ms / 1000)
    r = np.linspace(0, 1, n)[:, None]
    x = x.copy()
    x[:n] *= r
    x[-n:] *= r[::-1]
    return x


def trilha_dialogo():
    """faixa 0:a:0 (voz do Bruno + voz do Rito + jogo) por batida; congelamentos em silêncio"""
    out = np.zeros((int(SR * TOTAL) + SR, 2), np.float32)
    for B in BEATS:
        x = fade(extrair(B["a"], B["d"], 0))
        if B["id"] == "b7":                       # explosão do Nexus: o som do jogo em destaque
            g = extrair(B["a"], B["d"], 2)
            n = min(len(x), len(g))
            x = x[:n] + 0.9 * fade(g[:n])
        i = int(SR * B["t0"])
        out[i:i + len(x)] += x
    return out[: int(SR * TOTAL)]


def envelope(pontos, n):
    """pontos = [(t, ganho_linear)], interpolação linear"""
    ts = np.array([p[0] for p in pontos]) * SR
    gs = np.array([p[1] for p in pontos])
    return np.interp(np.arange(n), ts, gs).astype(np.float32)


def trilha_musica(n):
    p = TMP / "musica_bruta.wav"
    if not p.exists():
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{M0}", "-t", f"{TOTAL + 1}", "-i", str(MUSICA),
             "-ac", "2", "-ar", str(SR), str(p)])
    m = ler_wav(p)[:n]
    m = np.pad(m, ((0, max(0, n - len(m))), (0, 0)))
    # abafada (passa-baixa) da morte em b3 até o fim de b3
    sos = butter(4, 450, "low", fs=SR, output="sos")
    abaf = sosfilt(sos, m, axis=0).astype(np.float32)
    i0, i1 = int(SR * MORTE_B3), int(SR * POR_ID["b4a"]["t0"])
    xf = int(SR * 0.08)
    w = np.zeros(n, np.float32)
    w[i0:i1] = 1
    w[i0 - xf:i0] = np.linspace(0, 1, xf)
    w[i1:i1 + xf] = np.linspace(1, 0, xf)
    m = m * (1 - w[:, None]) + abaf * w[:, None] * 1.6
    # ganho: base, cortes secos (punch, Nexus) e retorno no fim
    b5c, b6a, b7, b8 = (POR_ID[k]["t0"] for k in ("b5c", "b6a", "b7", "b8"))
    base = db(-15)
    g = envelope([(0, 0), (0.35, base), (b5c - 0.03, base), (b5c, 0), (b6a, 0), (b6a + 0.25, base), (b7 - 0.15, base), (b7, 0),
                  (b8, 0), (b8 + 0.05, base * 1.25), (TOTAL - 0.08, base * 1.25), (TOTAL, 0)], n)
    # abaixa sob qualquer fala (ducking pelas legendas)
    duck = np.ones(n, np.float32)
    for quem, bt, _, s0, s1 in FALAS:
        a0, a1 = int(SR * (T(bt, s0) - 0.08)), int(SR * (T(bt, s1) + 0.15))
        duck[max(0, a0):a1] = db(-8)
    k = int(SR * 0.12)
    c = np.concatenate([[0], np.cumsum(duck, dtype=np.float64)])               # média móvel por soma acumulada (convolve trava)
    idx = np.arange(n)
    lo, hi = np.clip(idx - k // 2, 0, n), np.clip(idx + k // 2, 0, n)
    duck = ((c[hi] - c[lo]) / np.maximum(hi - lo, 1)).astype(np.float32)
    return m * (g * duck)[:, None]


def bonk():
    d = 0.22
    tt = np.arange(int(SR * d)) / SR
    f = np.where(tt < 0.09, 620.0, 415.0)
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.35 + np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.65
    env = np.where(tt < 0.09, np.exp(-18 * tt), np.exp(-14 * (tt - 0.09))) * np.minimum(1, tt * 400)
    sos = butter(2, 2500, "low", fs=SR, output="sos")
    return sosfilt(sos, x * env).astype(np.float32)


def trilha_sfx(n):
    s = np.zeros(n, np.float32)

    def por(x, t, vol):
        i = int(SR * t)
        x = np.asarray(x, np.float32)[: n - i]
        s[i:i + len(x)] += x * vol

    for tt, _ in PLACAR[1:3]:
        por(bonk(), tt, 0.42)
    por(sfx_din.whoosh(), POR_ID["b6a"]["t0"] - 0.25, 0.35)
    return np.stack([s, s], axis=1)


def montar_audio():
    dial = trilha_dialogo()
    n = len(dial)
    mus = trilha_musica(n)
    sfx = trilha_sfx(n)
    gravar_wav(TMP / "dialogo.wav", dial)
    mix = dial + mus + sfx
    bruto = TMP / "mix_bruto.wav"
    gravar_wav(bruto, mix * 0.8)
    r = run(["ffmpeg", "-hide_banner", "-i", str(bruto), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    js = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    final = TMP / "mix_final.wav"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(bruto), "-af",
         f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
         f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true,aresample={SR}", "-ar", str(SR), str(final)])
    return final


# ---------------------------------------------------------------- legendas e textos (ASS)
def ts(x):
    x = max(0, x)
    return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"


CORES = {"V": r"{\c&HFFFFFF&\3c&H5A3A00&}", "A": r"{\c&H4AD8FF&}"}


def marcar(txt, base):
    for k, c in CORES.items():
        txt = txt.replace("{" + k + "}", c)
    return txt.replace("{/}", base)


def gerar_ass():
    L = []
    L.append("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\nScaledBorderAndShadow: yes\n")
    L.append("[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
             "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding")
    st = [
        ("Bruno", 96, "&H00FFFFFF", "&H00000000", 0, 1, 7, 0),
        ("Rito", 88, "&H00D2E34F", "&H00301800", 0, 1, 7, 0),
        ("Rotulo", 44, "&H00D2E34F", "&H00301800", 0, 1, 4, 0),
        ("MF", 80, "&H004AC8F5", "&H00000000", -1, 1, 7, 0),
        ("RotuloMF", 42, "&H004AC8F5", "&H00000000", 0, 1, 4, 0),
        ("Punch", 116, "&H00FFFFFF", "&H00000000", 0, 1, 10, 0),
        ("Caixa", 70, "&H00FFFFFF", "&H00000000", 0, 3, 14, 0),
        ("Placar", 46, "&H00FFFFFF", "&H00000000", 0, 3, 10, 0),
    ]
    for nome, tam, cor, contorno, ital, borda, out, sh in st:
        back = "&H90000000" if borda == 3 else "&H00000000"
        oc = "&H90000000" if borda == 3 else contorno
        L.append(f"Style: {nome},Anton,{tam},{cor},&H000000FF,{oc},{back},0,{ital},0,0,100,100,1,0,{borda},{out},{sh},5,40,40,0,1")
    L.append("\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text")
    pop = r"{\fscx82\fscy82\t(0,90,\fscx100\fscy100)}"

    def ev(t0, t1, estilo, txt, layer=1):
        L.append(f"Dialogue: {layer},{ts(t0)},{ts(t1)},{estilo},,0,0,0,,{txt}")

    # gancho
    ev(0.0, 2.6, "Caixa", r"{\pos(540,880)\fad(80,150)}MEU COACH DE IA É OTIMISTA DEMAIS")
    # falas
    blocos_rito = []
    for quem, bt, txt, s0, s1 in FALAS:
        t0, t1 = T(bt, s0), T(bt, s1)
        if quem == "bruno":
            ev(t0, t1, "Bruno", r"{\pos(540,1680)}" + pop + marcar(txt, r"{\c&HFFFFFF&}"))
        elif quem == "rito":
            ev(t0, t1, "Rito", r"{\pos(540,1680)}" + pop + marcar(txt, r"{\c&HD2E34F&\3c&H301800&}"))
            blocos_rito.append((t0, t1))
        elif quem == "mf":
            ev(t0, t1, "RotuloMF", r"{\pos(540,1545)\fad(80,80)}MISS FORTUNE (FALA DO JOGO)")
            ev(t0, t1, "MF", r"{\pos(540,1685)\q0}" + pop + "Estou com um bom pressentimento\\Nquanto a isso.")
        else:
            ev(t0, min(t1, POR_ID["b5c"]["t0"] + POR_ID["b5c"]["dur"]), "Punch",
               r"{\pos(540,1450)\fscx70\fscy70\t(0,110,\fscx100\fscy100)}" + txt)
    # rótulo do Rito por bloco contínuo
    junt = []
    for t0, t1 in blocos_rito:
        if junt and t0 - junt[-1][1] < 0.3:
            junt[-1][1] = t1
        else:
            junt.append([t0, t1])
    for t0, t1 in junt:
        ev(t0, t1, "Rotulo", r"{\pos(540,1540)\fad(60,60)}RITO · COACH DE IA")
    # etiqueta de salto no tempo
    b6a = POR_ID["b6a"]["t0"]
    ev(b6a, b6a + 1.3, "Caixa", r"{\pos(540,716)\fad(60,120)\c&H4AD8FF&}6 MIN DEPOIS")
    # placar fixo (some na webcam cheia)
    b5c = POR_ID["b5c"]
    esconde = (b5c["t0"], b5c["t0"] + b5c["dur"])
    mudancas = [p[0] for p in PLACAR] + [TOTAL]
    for i, (t0, val) in enumerate(PLACAR):
        t1 = mudancas[i + 1]
        partes = [(t0, t1)] if not (t0 < esconde[1] and t1 > esconde[0]) else [(t0, esconde[0]), (esconde[1], t1)]
        for k, (p0, p1) in enumerate(partes):
            if p1 - p0 <= 0.01:
                continue
            treme = r"\t(0,80,\fscx130\fscy130)\t(80,260,\fscx100\fscy100)" if (i > 0 and k == 0) else ""
            extra = r" {\c&H4AD8FF&}+ NEXUS" if i == 3 and p0 >= NEXUS else ""
            ev(p0, p1, "Placar", r"{\an9\pos(1050,662)}TORRES PERDIDAS {\c&H3C3CFF&" + treme + "}" + str(val) + extra, 2)
    # OTIMISMO 100% (fixo; pulsa no fim)
    fim_pulso = TOTAL - 0.9
    for p0, p1 in [(0.0, esconde[0]), (esconde[1], fim_pulso)]:
        ev(p0, p1, "Placar", r"{\an9\pos(1050,734)}OTIMISMO DO RITO {\c&HD2E34F&}100%", 2)
    ev(fim_pulso, TOTAL, "Placar", r"{\an9\pos(1050,734)\t(0,160,\fscx125\fscy125)\t(160,420,\fscx112\fscy112)}"
                                   r"OTIMISMO DO RITO {\c&HD2E34F&}100%", 2)
    (TMP / "textos.ass").write_text("\n".join(L) + "\n", encoding="utf-8")
    return junt


# ---------------------------------------------------------------- montagem final
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    TMP.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"total {TOTAL:.2f} s")
    for B in BEATS:
        print(f"  {B['id']:4} {B['t0']:6.2f}-{B['t0'] + B['dur']:6.2f}  fonte {B['a']:.2f}-{B['b']:.2f}  {B['lay']}")
    if "--plano" in sys.argv:
        return
    segs = [render_beat(B) for B in BEATS]
    lista = TMP / "lista.txt"
    lista.write_text("".join(f"file '{p.as_posix()}'\n" for p in segs), encoding="utf-8")
    bruto = TMP / "video_bruto.mp4"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", str(bruto)])
    audio = montar_audio()
    junt = gerar_ass()
    en = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in junt)
    ass = (TMP / "textos.ass").as_posix().replace(":", "\\:")
    fd = FONTES.as_posix().replace(":", "\\:")
    dest = OUT / "amostra_rito_otimista_demais.mp4"
    run(["ffmpeg", "-hide_banner", "-y", "-i", str(bruto), "-i", str(TMP / "dialogo.wav"), "-i", str(audio),
         "-filter_complex",
         f"[1:a]showwaves=s=620x80:mode=cline:rate={FPS}:colors=0x4FE3D2:scale=sqrt,format=rgba[w];"
         f"[0:v][w]overlay=230:1812:enable='{en}'[v1];[v1]subtitles='{ass}':fontsdir='{fd}'[v]",
         "-map", "[v]", "-map", "2:a", *ENC, "-c:a", "aac", "-b:a", "256k", "-t", f"{TOTAL:.3f}", "-movflags", "+faststart", str(dest)])
    leve = OUT / "celular_amostra_rito.mp4"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(dest), "-vf", "scale=720:1280", "-c:v", "libx264", "-crf", "26",
         "-preset", "medium", "-c:a", "aac", "-b:a", "128k", str(leve)])
    print(dest, leve)


if __name__ == "__main__":
    main()
