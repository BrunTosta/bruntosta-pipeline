"""Short do Rito V2.2 (15/11): a MESMA edição da V2.1 dinâmica (40 s, timeline já aprovada) com o estilo do teste curto v5
(já aprovado pelo Bruno): legendas Impact em CAIXA ALTA (y=1380 no jogo, 1150 na DERROTA), sombra difusa, cor por significado,
selo "RITO IA" com barras de volume real, card de chat REAL (Kayn aliado), espiadinha inclinada com "?" no "meio difícil",
desfoque suave no "DIFÍCIL", placar com ícones (torre/robô), gradiente de leitura, DERROTA sem música + ding no 100%,
SFX pelos gatilhos do sfx_manager. Nada de função nova: reaproveita amostra_rito_v2_1 (render, áudio) e o sfx_manager.
NÃO altera o pipeline nem a V2.1 (segmentos idênticos são só LIDOS do cache dela). Não publica.
Saída: saida/amostra_direcao_v2_2_2026-11-15/   Temporários: trabalho/amostra_direcao_v2_2_2026-11-15/
"""
import importlib.util
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
_spec = importlib.util.spec_from_file_location("v21", RAIZ / "scripts" / "amostra_rito_v2_1_2026-11-15.py")
v21 = importlib.util.module_from_spec(_spec)
_argv, sys.argv = sys.argv, [sys.argv[0]]
_spec.loader.exec_module(v21)            # modo dinâmico: funções de corte, PiP, cartaz, áudio
sys.argv = _argv
import sfx_manager as SM  # noqa: E402

V, C, CAM, SR, FPS = v21.V, v21.C, v21.CAM, v21.SR, v21.FPS
run, ENC = v21.run, v21.ENC
OUT = RAIZ / "saida" / "amostra_direcao_v2_2_2026-11-15"
TMP = RAIZ / "trabalho" / "amostra_direcao_v2_2_2026-11-15"
V21_SEG = RAIZ / "trabalho" / "amostra_direcao_v2_1_2026-11-15" / "dinamica"
FONTE = RAIZ / "assets" / "fonts" / "Anton-Regular.ttf"
FONTE_LEG = Path("C:/Windows/Fonts/impact.ttf")

# timeline da V2.1 dinâmica; "reusa" = segmento visualmente idêntico (lido do cache da V2.1)
SEGS = [
    dict(id="h1", kind="jogo", a=1213.90, b=1215.40, cx=940, freeze=4.05, zoom_freeze=True, pip=(620, 1480, 400, 2.55, "pop"),
         audio=[("a0", 1213.90, 1215.95, 0, 0.0), ("a0", 1216.25, 1219.30, 0, 2.50)]),
    dict(id="m1", reusa=True, a=1281.85, b=1284.70, audio=[("a0", 1281.85, 1284.70), ("a2", 1281.85, 1284.70, 6)]),
    dict(id="t1", reusa=True, a=1291.75, b=1293.40, audio=[("a0", 1291.75, 1293.40)]),
    dict(id="d1", kind="d1", a=1305.05, b=1309.60, cx=950, audio=[("a0", 1305.05, 1309.60)]),
    dict(id="r1", kind="jogo", a=1310.85, b=1317.40, cx=1350, top=True, pip=(640, 1490, 400, 0.0, "segue"), audio=[("a0", 1310.85, 1317.40)]),
    dict(id="p0a", reusa=True, a=1316.75, b=1316.83, speed=0.4, audio=[("a2", 1317.40, 1319.15, -14)]),
    dict(id="p0b", reusa=True, a=1316.83, b=1317.45, speed=0.4, audio=[]),
    dict(id="p1", reusa=True, a=1317.45, b=1319.70, audio=[("a0", 1317.45, 1319.70)]),
    dict(id="p2", reusa=True, a=1319.70, b=1320.30, audio=[]),
    dict(id="b1", kind="b1", a=1653.30, b=1658.90, cx=1370, top=True, audio=[("a0", 1653.30, 1658.90)]),
    dict(id="b2", kind="peek", a=1661.95, b=1664.00, cx=1150, top=True, audio=[("a0", 1661.95, 1664.00, 5)]),
    dict(id="n0", reusa=True, a=1729.95, b=1730.20, audio=[("a0", 1729.95, 1730.20)]),
    dict(id="n1", reusa=True, a=1730.20, b=1731.00, speed=0.5, audio=[("a0lento", 1730.20, 1731.00, 0), ("a2", 1730.20, 1730.60, 3)]),
    dict(id="n2", reusa=True, a=1731.00, b=1732.60, audio=[("a0", 1731.00, 1732.60), ("a2", 1731.00, 1732.60, 6)]),
    dict(id="f1", kind="cartaz", a=1746.35, b=1749.35, frame=1732.60, pip=(340, 1330, 400, 0.10, "pop"), audio=[("a0", 1746.35, 1749.35)]),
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


def T(sid, src):
    S = SEG[sid]
    return S["t0"] + (src - S["a"]) / S["speed"]


T_MORTE = SEG["h1"]["t0"] + 1.50
T_TORRE = T("t1", 1292.2)
T_NEXUS = T("n1", 1730.5)
PASSOS = [SEG["b1"]["t0"], SEG["b1"]["t0"] + 0.5, SEG["b1"]["t0"] + 1.0]
BLUR = (1306.95, 1307.55)
CHAT = (1656.00, 1658.90)
T_GALERA = T("f1", 1748.65)

VERDE, VERMELHO = r"{\c&H66FF00&}", r"{\c&H4646FF&}"
FALAS = [  # (seg, texto, ini, fim, estilo, anima)
    ("h1", "Fica tranquilo,", 1214.70, 1215.95, "Rito", False),
    ("h2", "a gente consegue", 1216.30, 1217.05, "Rito", False),
    ("h2", "recuperar o espaço", 1217.05, 1218.05, "Rito", False),
    ("h2", "e {G}VIRAR{/}", 1218.05, 1218.65, "Rito", True),
    ("h2", "a partida.", 1218.65, 1219.30, "Rito", False),
    ("m1", "Estou com um bom pressentimento", 1282.00, 1283.75, "MF", False),
    ("m1", "quanto a isso.", 1283.75, 1284.70, "MF", False),
    ("d1", "É muito {R}DIFÍCIL{/}", 1305.10, 1307.55, "Bruno", True),
    ("d1", "jogar LoL,", 1307.55, 1308.45, "Bruno", False),
    ("d1", "meu Deus.", 1308.45, 1309.60, "Bruno", False),
    ("r1", "LoL tem dessas, cara.", 1311.00, 1312.80, "Rito", False),
    ("r1", "A partida tá dura,", 1312.85, 1314.10, "Rito", False),
    ("r1", "mas a {G}UNIÃO{/}", 1314.15, 1314.85, "Rito", True),
    ("r1", "do nosso time", 1314.85, 1315.55, "Rito", False),
    ("r1", "vai fazer a gente", 1315.55, 1316.55, "Rito", False),
    ("r1", "reverter isso.", 1316.55, 1317.40, "Rito", False),
    ("p1", "Mas o time", 1317.48, 1318.10, "Bruno", True),
    ("p1", "não tem", 1318.10, 1318.50, "Bruno", True),
    ("p1", "{R}UNIÃO,{/}", 1318.50, 1319.20, "Bruno", True),
    ("p1", "Rito.", 1319.20, 1319.75, "Bruno", True),
    ("b1", "O time inimigo", 1653.50, 1654.95, "Rito", False),
    ("b1", "pegou o {R}Barão{/},", 1654.95, 1656.05, "Rito", False),
    ("b1", "mas a gente ainda", 1656.05, 1656.95, "Rito", False),
    ("b1", "pode defender", 1656.95, 1657.85, "Rito", False),
    ("b1", "e {G}VIRAR{/}", 1657.85, 1658.35, "Rito", True),
    ("b1", "esse jogo.", 1658.35, 1658.90, "Rito", False),
    ("b2", "Meio {R}difícil{/}, hein?", 1662.00, 1663.30, "Bruno", False),
    ("b2", "Mas vamos tentar.", 1663.30, 1664.00, "Bruno", False),
    ("f1", "buscar uma boa luta", 1746.35, 1747.65, "Rito", False),
    ("f1", "pra {G}VIRAR{/}", 1747.65, 1748.20, "Rito", True),
    ("f1", "o jogo,", 1748.20, 1748.65, "Rito", False),
    ("f1", "galera.", 1748.65, 1749.35, "Rito", False),
]
Y_FINAL = 1150
Y_JOGO = 1380


# ------------------------------------------------------------------ artes próprias (mesmas do teste v5)
def artes():
    TMP.mkdir(parents=True, exist_ok=True)
    g = TMP / "gradiente.png"
    im = Image.new("RGBA", (1080, 500), (0, 0, 0, 0))
    px = im.load()
    for y in range(500):
        a = int(255 * 0.82 * (y / 499) ** 1.4)
        for x in range(1080):
            px[x, y] = (0, 0, 0, a)
    im.save(g)
    torre = TMP / "icone_torre.png"
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(18, 60), (46, 60), (40, 22), (24, 22)], fill=(235, 235, 240, 255), outline=(0, 0, 0, 255))
    d.rectangle([20, 12, 44, 24], fill=(235, 235, 240, 255), outline=(0, 0, 0, 255))
    for x0 in (20, 29, 38):
        d.rectangle([x0, 6, x0 + 6, 12], fill=(235, 235, 240, 255), outline=(0, 0, 0, 255))
    d.ellipse([28, 30, 36, 38], fill=(255, 70, 70, 255))
    im.save(torre)
    robo = TMP / "icone_robo.png"
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.line([32, 4, 32, 14], fill=(79, 227, 210, 255), width=4)
    d.ellipse([28, 2, 36, 10], fill=(79, 227, 210, 255))
    d.rounded_rectangle([8, 14, 56, 58], 12, fill=(20, 40, 50, 255), outline=(79, 227, 210, 255), width=4)
    d.ellipse([18, 28, 28, 38], fill=(0, 255, 102, 255))
    d.ellipse([36, 28, 46, 38], fill=(0, 255, 102, 255))
    d.rounded_rectangle([20, 44, 44, 50], 3, fill=(79, 227, 210, 255))
    im.save(robo)
    q = TMP / "interrogacao.png"
    im = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([6, 6, 144, 144], fill=(255, 210, 60, 255), outline=(20, 10, 0, 255), width=8)
    d.text((75, 78), "?", font=ImageFont.truetype(str(FONTE), 110), fill=(20, 10, 0, 255), anchor="mm")
    im.save(q)
    chat = TMP / "card_chat.png"
    im = Image.new("RGBA", (940, 170), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 939, 169], 26, fill=(10, 14, 22, 215), outline=(90, 160, 255, 255), width=4)
    d.text((28, 16), "[Todos] Kayn (aliado):", font=ImageFont.truetype(str(FONTE), 40), fill=(110, 180, 255, 255))
    d.text((28, 66), "GP IS LOSING AGAINST RYLAY YORICK MAN", font=ImageFont.truetype(str(FONTE), 44), fill=(255, 255, 255, 255))
    d.text((28, 122), "(o nosso GP tá perdendo pro Yorick)", font=ImageFont.truetype(str(FONTE), 32), fill=(200, 200, 210, 255))
    im.save(chat)
    selo = TMP / "selo_rito.png"
    im = Image.new("RGBA", (470, 84), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 469, 83], 42, fill=(8, 20, 28, 225), outline=(0, 229, 255, 255), width=4)
    im.alpha_composite(Image.open(robo).resize((56, 56)), (18, 14))
    d.text((88, 42), "RITO IA", font=ImageFont.truetype(str(FONTE), 46), fill=(0, 229, 255, 255), anchor="lm")
    im.save(selo)
    return g, torre, robo, q, chat, selo


# ------------------------------------------------------------------ vídeo
def render(S, q):
    if S.get("reusa"):
        src = V21_SEG / f"{S['id']}.mp4"
        assert src.exists(), f"falta o segmento da V2.1: {src}"
        return src
    dest = TMP / f"{S['id']}.mp4"
    if dest.exists():
        return dest
    a, d, dur = S["a"], S["b"] - S["a"], S["dur"]
    if S["kind"] in ("jogo", "cartaz"):          # mesma função da V2.1, com outro id/posição de janelinha
        r = v21.render_din(dict(S, id=f"v22_{S['id']}"))
        shutil.copyfile(r, dest)
        return dest
    jogo = v21.corte_jogo(S)
    ins = ["-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", V]
    if S["kind"] == "d1":
        b0, b1 = BLUR[0] - a, BLUR[1] - a
        m, bd = v21.mascaras(400)
        ins += ["-ss", f"{a + CAM:.3f}", "-t", f"{dur:.3f}", "-i", C, "-loop", "1", "-i", m, "-loop", "1", "-i", bd]
        pf, pos, ini = v21.pip_filtro(1, 2, 3, 640, 1490, 400, 0.0, "pop", dur)
        f = (f"[0:v]{jogo},fps={FPS},split[g0][g1];[g1]boxblur=10:2,format=rgba,"
             f"fade=t=in:st={b0}:d=0.08:alpha=1,fade=t=out:st={b1 - 0.10}:d=0.10:alpha=1[gb];"
             f"[g0][gb]overlay=0:0:enable='between(t,{b0},{b1})'[g];{pf};[g][pip]overlay={pos}:eval=frame[v]")
    elif S["kind"] == "b1":
        f = f"[0:v]{jogo},fps={FPS}[v]"
    else:  # peek
        ins += ["-ss", f"{a + CAM:.3f}", "-t", f"{dur:.3f}", "-i", C, "-loop", "1", "-i", q]
        k = "min(1,t/0.16)"
        f = (f"[0:v]{jogo},fps={FPS}[g];"
             f"[1:v]crop=600:600:580:300,scale=620:620:flags=lanczos,format=rgba,"
             f"pad=680:680:30:30:color=white@1,rotate=-12*PI/180:ow=800:oh=800:c=none,fps={FPS}[pk];"
             f"[2:v]format=rgba,fps={FPS}[qq];"
             f"[g][pk]overlay=x='1080-(1080-230)*{k}':y=470:eval=frame[g2];"
             f"[g2][qq]overlay=x=120:y=400:enable='between(t,0.25,0.55)+between(t,0.75,1.05)+gte(t,1.25)'[v]")
    run(["ffmpeg", "-hide_banner", "-y", *ins, "-filter_complex", f, "-map", "[v]", "-an", *ENC, "-t", f"{dur:.3f}", dest])
    return dest


# ------------------------------------------------------------------ áudio
def montar_audio():
    n = int(SR * TOTAL)
    dial = np.zeros((n, 2), np.float32)
    for S in SEGS:
        i = int(SR * S["t0"])
        for item in S["audio"]:
            tipo, a, b = item[:3]
            j = i + (int(SR * item[4]) if len(item) > 4 else 0)
            x = v21.fade(v21.extrair(tipo, a, b), 12) * (v21.db(item[3]) if len(item) > 3 else 1.0)
            x = x[: n - j]
            dial[j:j + len(x)] += x
    # música: mesma dinâmica da V2.1 (abafa na morte, silêncio na MF, volta na torre, cresce no discurso, corta antes da
    # resposta, volta no Barão) — e, como no teste v5, SOME de vez no Nexus até o fim (DERROTA só com jogo + Rito)
    m = v21.ler_wav(v21.COMUM / "musica_bruta.wav")
    m = np.pad(m, ((0, max(0, n - len(m))), (0, 0)))[:n].copy()
    from scipy.signal import butter, sosfilt
    abaf = sosfilt(butter(4, 380, "low", fs=SR, output="sos"), m, axis=0).astype(np.float32) * 1.5
    i0, i1 = int(SR * T_MORTE), int(SR * SEG["m1"]["t0"])
    w = np.zeros(n, np.float32)
    w[i0:i1] = 1
    xf = int(SR * 0.06)
    w[i0:i0 + xf] = np.linspace(0, 1, xf)
    m = m * (1 - w[:, None]) + abaf * w[:, None]
    base = v21.db(-15)
    r1, p0a, b1, n0, m1 = (SEG[k]["t0"] for k in ("r1", "p0a", "b1", "n0", "m1"))
    g = v21.env([(0, base * 1.8), (0.72, base * 1.8), (1.0, base), (T_MORTE, base), (T_MORTE + 0.08, base * 0.75),
                 (m1 - 0.35, base * 0.75), (m1, 0), (T_TORRE - 0.01, 0), (T_TORRE, base), (r1, base), (p0a - 0.05, base * 2.0),
                 (p0a, 0), (b1, 0), (b1 + 0.12, base), (n0 - 0.25, base), (n0, 0), (TOTAL, 0)], n)
    duck = np.ones(n, np.float32)
    for sid, _txt, s0, s1, _st, _a in FALAS:
        duck[max(0, int(SR * (T(sid, s0) - 0.08))):int(SR * (T(sid, s1) + 0.15))] = v21.db(-5) if sid == "r1" else v21.db(-7)
    m = m * (g * v21.media_movel(duck, int(SR * 0.12)))[:, None]
    # SFX pelos gatilhos (catálogo com licença)
    linha = [("ON_COUNTER_INCREMENT", T_TORRE, {"valor": 3}),
             ("ON_COUNTER_INCREMENT", PASSOS[0], {"valor": 3}), ("ON_COUNTER_INCREMENT", PASSOS[1], {"valor": 6}),
             ("ON_COUNTER_INCREMENT", PASSOS[2], {"valor": 8}), ("ON_CHAT_CARD_ENTER", T("b1", CHAT[0]), {}),
             ("ON_WEBCAM_STICKER_ENTER", SEG["b2"]["t0"] - 0.05, {}), ("ON_PING_ICON_SHOW", SEG["b2"]["t0"] + 0.25, {}),
             ("ON_OPTIMISM_FLASH", T_GALERA, {})]
    sfx, rel = SM.build_sfx_audio_track(SM.eventos(linha), TOTAL, SR)
    (TMP / "sfx_relatorio.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")
    # baque grave no freeze da morte (o mesmo da V2.1)
    tt = np.arange(int(SR * 0.4)) / SR
    f = 75 * np.exp(-tt * 3) + 38
    baque = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9) * np.minimum(1, tt * 300) * 0.6
    i = int(SR * T_MORTE)
    sfx[i:i + len(baque)] += np.stack([baque, baque], 1)[: n - i]
    v21.gravar_wav(TMP / "dialogo.wav", dial)
    bruto = TMP / "mix_bruto.wav"
    v21.gravar_wav(bruto, (dial + m + sfx) * 0.8)
    r = run(["ffmpeg", "-hide_banner", "-i", bruto, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    js = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    final = TMP / "mix_final.wav"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", bruto, "-af",
         f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
         f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true", "-ar", str(SR), final])
    return final


# ------------------------------------------------------------------ textos
def gerar_ass():
    L = ["[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\nScaledBorderAndShadow: yes\n",
         "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
         "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
         "Style: Bruno,Impact,157,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,8,0,5,40,40,0,1",
         "Style: Rito,Impact,157,&H00FFE500,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,8,0,5,40,40,0,1",
         "Style: MF,Impact,157,&H004AC8F5,&H000000FF,&H00000000,&H00000000,0,-1,0,0,100,100,1,0,1,8,0,5,40,40,0,1",
         "Style: Sombra,Impact,157,&H00000000,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,9,0,5,40,40,0,1",
         "Style: Chip,Anton,44,&H004AC8F5,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,5,0,5,0,0,0,1",
         "Style: Placar,Anton,58,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,6,0,4,0,0,0,1",
         "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    pop = r"{\fscx82\fscy82\t(0,90,0.5,\fscx100\fscy100)}"

    def ev(a, b, st, txt, layer=1):
        L.append(f"Dialogue: {layer},{v21.ts(a)},{v21.ts(b)},{st},,0,0,0,,{txt}")

    fonte = ImageFont.truetype(str(FONTE_LEG), 157)
    for sid, txt, s0, s1, st, anima in FALAS:
        a, b = T(sid, s0), T(sid, s1)
        y = Y_FINAL if sid == "f1" else Y_JOGO
        base = {"Bruno": r"{\c&HFFFFFF&}", "Rito": r"{\c&HFFE500&}", "MF": r"{\c&H4AC8F5&}"}[st]
        txt = txt.upper()
        corpo = txt.replace("{G}", VERDE).replace("{R}", VERMELHO).replace("{/}", base)
        limpo = txt.replace("{G}", "").replace("{R}", "").replace("{/}", "")
        larg = fonte.getlength(limpo) + 16
        tam = 157 if larg <= 810 else int(157 * 810 / larg)
        an = pop if anima else r"{\fad(40,0)}"
        ev(a, b, "Sombra", rf"{{\pos(545,{y + 12})\fs{tam}\blur9\alpha&H1E&}}" + an + limpo, 0)
        ev(a, b, st, rf"{{\pos(540,{y})\fs{tam}}}" + an + corpo, 1)
    ev(T("m1", 1282.0), T("m1", 1284.7), "Chip", r"{\pos(540,1250)\fad(80,80)}MISS FORTUNE (FALA DO JOGO)")
    # placar (ícones por overlay; aqui números): torre 2→3, Barão 3→6→8, Nexus 11 + NEXUS até o fim
    yb = 222
    janelas = [(SEG["t1"]["t0"], T_TORRE + 1.6, [(SEG["t1"]["t0"], "2"), (T_TORRE, "3")]),
               (SEG["b1"]["t0"], PASSOS[-1] + 1.4, [(PASSOS[0], "3"), (PASSOS[1], "6"), (PASSOS[2], "8")]),
               (T_NEXUS, TOTAL, [(T_NEXUS, r"11 {\c&H4AD8FF&\fs44}+ NEXUS")])]
    for j0, j1, valores in janelas:
        cortes = sorted({j0, j1, *[t_ for t_, _ in valores]})
        for a, b in zip(cortes, cortes[1:]):
            atual = [v for t_, v in valores if t_ <= a + 1e-6][-1]
            muda = any(abs(t_ - a) < 1e-6 for t_, _ in valores) and not (a == SEG["t1"]["t0"])
            if muda:
                for i, dx in enumerate((6, -6, 5, -5, 3, 0)):
                    s0_, s1_ = a + i * 0.05, (min(b, a + (i + 1) * 0.05) if i < 5 else b)
                    esc = 145 - i * 9 if i < 5 else 100
                    ev(s0_, s1_, "Placar", rf"{{\pos({800 + dx},{yb})\fscx{esc}\fscy{esc}\c&H4646FF&}}" + atual, 3)
            else:
                ev(a, b, "Placar", rf"{{\pos(800,{yb})\c&H4646FF&}}" + atual, 3)
        partes = [(j0, j1, "")] if j1 < TOTAL else [(j0, T_GALERA, ""), (T_GALERA, TOTAL, r"\t(0,140,\fscx125\fscy125)\t(140,380,\fscx100\fscy100)")]
        for a, b, fx in partes:
            ev(a, b, "Placar", rf"{{\pos(800,{yb + 84}){fx}\c&H66FF00&}}100%", 3)
    (TMP / "textos.ass").write_text("\n".join(L) + "\n", encoding="utf-8")
    return janelas


def falas_rito():
    blocos = []
    for sid, _t, s0, s1, st, _a in FALAS:
        if st != "Rito":
            continue
        a, b = T(sid, s0) - 0.05, T(sid, s1) + 0.05
        if blocos and a - blocos[-1][1] < 0.4:
            blocos[-1][1] = b
        else:
            blocos.append([a, b])
    return [tuple(x) for x in blocos]


def barras(fr):
    pasta = TMP / "barras"
    if pasta.exists():
        shutil.rmtree(pasta)
    pasta.mkdir()
    dial = v21.ler_wav(TMP / "dialogo.wav").mean(axis=1)
    fases = np.random.default_rng(11).uniform(0, 6.28, 5)
    vazio = None
    for k in range(int(TOTAL * FPS) + 2):
        t_ = k / FPS
        dest = pasta / f"{k:05d}.png"
        if not any(a <= t_ <= b for a, b in fr):
            if vazio is None:
                Image.new("RGBA", (150, 52), (0, 0, 0, 0)).save(dest)
                vazio = dest.read_bytes()
            else:
                dest.write_bytes(vazio)
            continue
        i0, i1 = int((t_ - 0.03) * SR), int((t_ + 0.03) * SR)
        v = float(np.sqrt(np.mean(dial[max(0, i0):i1] ** 2)) + 1e-9)
        nivel = min(1.0, max(0.0, (20 * np.log10(v) + 45) / 30))
        im = Image.new("RGBA", (150, 52), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for j in range(5):
            h = 6 + 44 * nivel * (0.55 + 0.45 * np.sin(t_ * 17 + fases[j]) ** 2)
            x0 = 8 + j * 28
            d.rounded_rectangle([x0, 26 - h / 2, x0 + 16, 26 + h / 2], 6, fill=(0, 255, 102, 255) if j % 2 == 0 else (0, 229, 255, 255))
        im.save(dest)
    return pasta


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    g, torre, robo, q, chat, selo = artes()
    print(f"total {TOTAL:.2f} s")
    segs = [render(S, q) for S in SEGS]
    lista = TMP / "lista.txt"
    lista.write_text("".join(f"file '{p.as_posix()}'\n" for p in segs), encoding="utf-8")
    bruto = TMP / "video_bruto.mp4"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", bruto])
    audio = montar_audio()
    janelas = gerar_ass()
    fr = falas_rito()
    pf_ = TMP / "fontes"
    pf_.mkdir(exist_ok=True)
    for src in (FONTE, FONTE_LEG):
        (pf_ / src.name).write_bytes(src.read_bytes())
    ass = (TMP / "textos.ass").as_posix().replace(":", "\\:")
    fd = pf_.as_posix().replace(":", "\\:")
    en_ic = "+".join(f"between(t,{j0:.2f},{j1:.2f})" for j0, j1, _ in janelas)
    en_selo = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in fr)
    # selo: acima da legenda no jogo; na DERROTA (legenda em 1150) fica logo abaixo dela
    t_f1 = SEG["f1"]["t0"]
    y_selo = f"if(gte(t,{t_f1}),1216,1216)"
    c0, c1 = T("b1", CHAT[0]), T("b1", CHAT[1])
    sobe = f"if(lt(t-{c0},0.18),1920-(1920-920)*(t-{c0})/0.18,920)"
    dest = OUT / "short_rito_v2_2.mp4"
    run(["ffmpeg", "-hide_banner", "-y", "-i", bruto, "-i", audio, "-loop", "1", "-i", g, "-loop", "1", "-i", torre, "-loop", "1", "-i", robo,
         "-loop", "1", "-i", chat, "-loop", "1", "-i", selo, "-framerate", str(FPS), "-i", barras(fr) / "%05d.png", "-filter_complex",
         f"[0:v][2:v]overlay=0:1420:shortest=1[a1];"
         f"[a1][3:v]overlay=700:190:enable='{en_ic}'[a2];[a2][4:v]overlay=700:274:enable='{en_ic}'[a3];"
         f"[a3][5:v]overlay=x=70:y='{sobe}':eval=frame:enable='between(t,{c0},{c1})'[a4];"
         f"[7:v]format=rgba[ondas];[a4][6:v]overlay=305:y='{y_selo}':enable='{en_selo}'[a5];"
         f"[a5][ondas]overlay=605:1232:enable='{en_selo}'[a6];[a6]subtitles='{ass}':fontsdir='{fd}'[v]",
         "-map", "[v]", "-map", "1:a", *ENC, "-c:a", "aac", "-b:a", "256k", "-t", f"{TOTAL:.3f}", "-movflags", "+faststart", dest])
    leve = OUT / "celular_short_rito_v2_2.mp4"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", dest, "-vf", "scale=720:1280", "-c:v", "libx264", "-crf", "26",
         "-preset", "medium", "-c:a", "aac", "-b:a", "128k", leve])
    print(dest, leve)


if __name__ == "__main__":
    main()
