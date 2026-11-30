"""Teste curto V4 (15/11): card do chat 90 px acima do selo do Rito; legendas em Impact (fonte do Windows) +45%, limitadas a
~75% da largura; clímax com 2,0 s da explosão do Nexus AO VIVO (som do jogo inteiro) antes de a DERROTA parar, e o Rito + a webcam
entrando 1,5 s depois do início da explosão (o banner já cravado). O ping "?" segue sintetizado: assets/missing_ping.wav não existe.
---
Teste curto V3 (15/11) "juice & pacing": SFX em cada elemento visual (impacto no contador 3→6→8, notificação no chat,
whoosh na espiadinha, ping "?" SINTETIZADO — o som da Riot não tem fonte com direito verificado), selo "RITO IA" com barras de áudio
quando o Rito fala, legendas em CAIXA ALTA maiores (auto-ajuste à largura), MF recentrada (+220 px) no trecho do Barão.
---
Teste curto V2 (15/11): 3 ajustes do Bruno sobre o teste curto — legendas +25% e y fixo 1380 na gameplay, desfoque suave
(raio 10, 0,6 s), DERROTA sem música (só o som real do jogo no banner + a voz do Rito no silêncio). O teste anterior fica intacto.
---
Teste curto (15/11, ~15 s) dos itens aproveitáveis da 2.ª resposta do Gemini, sobre cenas da V2.1 dinâmica.
Testa: gradiente de leitura na base · legenda com sombra difusa + cor por significado · placar com ícones próprios + tremor ·
desfoque do jogo em "é muito DIFÍCIL" · card de chat REAL (mensagem visível no chat da gravação, sem nick) ·
"espiadinha" (webcam fechada no rosto entrando inclinada pela lateral, com "?" desenhado aqui) · "ding" no 100% final.
NÃO usa código do Gemini; NÃO altera o pipeline nem a V2.1 (só lê o segmento f1 já renderizado dela). Não publica.
Saída: saida/teste_curto_rito_2026-11-15/   Temporários: trabalho/teste_curto_rito_2026-11-15/
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, sosfilt

RAIZ = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("v21", RAIZ / "scripts" / "amostra_rito_v2_1_2026-11-15.py")
v21 = importlib.util.module_from_spec(_spec)
_argv = sys.argv
sys.argv = [sys.argv[0]]
_spec.loader.exec_module(v21)           # modo dinâmico, só para reaproveitar funções e caches de áudio
sys.argv = _argv

V, C, CAM, SR, FPS = v21.V, v21.C, v21.CAM, v21.SR, v21.FPS
run, ENC = v21.run, v21.ENC
OUT = RAIZ / "saida" / "teste_curto_rito_2026-11-15" / "v4"
TMP = RAIZ / "trabalho" / "teste_curto_rito_2026-11-15" / "v4"
F1_V21 = RAIZ / "trabalho" / "amostra_direcao_v2_1_2026-11-15" / "dinamica" / "f1.mp4"
FONTE = RAIZ / "assets" / "fonts" / "Anton-Regular.ttf"
FONTE_LEG = Path("C:/Windows/Fonts/impact.ttf")          # fonte do sistema (Windows); só renderizada na imagem

SEGS = [
    dict(id="d1", a=1305.05, b=1309.60, cx=950, audio=[("a0", 1305.05, 1309.60)]),
    dict(id="b1", a=1653.30, b=1658.90, cx=1370, top=True, audio=[("a0", 1653.30, 1658.90)]),
    dict(id="b2", a=1661.95, b=1664.00, cx=1150, top=True, audio=[("a0", 1661.95, 1664.00, 5)]),
    # DERROTA: 1,4 s do som real do jogo no banner (faixa só de jogo), depois o Rito no silêncio (a fala veio depois da derrota)
    # clímax: 2,0 s da explosão ao vivo; o Rito e a webcam entram 1,5 s depois do início (a fala veio depois da derrota)
    dict(id="f1", a=1744.85, b=1749.55, audio=[("a0", 1730.40, 1732.40, 0, 0.0), ("a2", 1730.40, 1732.40, 6, 0.0), ("a0", 1746.35, 1749.35, 0, 1.50)]),   # estrondo reforçado pela faixa só de jogo
]
t = 0.0
for S in SEGS:
    S["dur"] = round(S["b"] - S["a"], 3)
    S["t0"] = round(t, 3)
    t += S["dur"]
TOTAL = round(t, 3)
SEG = {S["id"]: S for S in SEGS}


def T(sid, src):
    return SEG[sid]["t0"] + (src - SEG[sid]["a"])


PASSOS = [SEG["b1"]["t0"], SEG["b1"]["t0"] + 0.5, SEG["b1"]["t0"] + 1.0]     # contador 3 → 6 → 8, um impacto em cada
ROLA = PASSOS[1:]
BLUR = (1306.95, 1307.55)                       # desfoque suave só na palavra "DIFÍCIL" (0,6 s)
CHAT = (1656.00, 1658.90)                       # card do chat real durante "mas a gente ainda pode defender e VIRAR esse jogo"
T_GALERA = T("f1", 1748.65)


# ------------------------------------------------------------------ artes próprias (desenhadas aqui; nada da Riot)
def artes():
    TMP.mkdir(parents=True, exist_ok=True)
    g = TMP / "gradiente.png"                   # vinheta de leitura: alfa 0 em y=1420 até 0,82 em y=1920
    im = Image.new("RGBA", (1080, 500), (0, 0, 0, 0))
    px = im.load()
    for y in range(500):
        a = int(255 * 0.82 * (y / 499) ** 1.4)
        for x in range(1080):
            px[x, y] = (0, 0, 0, a)
    im.save(g)
    torre = TMP / "icone_torre.png"             # torre estilizada
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(18, 60), (46, 60), (40, 22), (24, 22)], fill=(235, 235, 240, 255), outline=(0, 0, 0, 255))
    d.rectangle([20, 12, 44, 24], fill=(235, 235, 240, 255), outline=(0, 0, 0, 255))
    for x0 in (20, 29, 38):
        d.rectangle([x0, 6, x0 + 6, 12], fill=(235, 235, 240, 255), outline=(0, 0, 0, 255))
    d.ellipse([28, 30, 36, 38], fill=(255, 70, 70, 255))
    im.save(torre)
    robo = TMP / "icone_robo.png"               # cabeça de robô simples (o Rito)
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.line([32, 4, 32, 14], fill=(79, 227, 210, 255), width=4)
    d.ellipse([28, 2, 36, 10], fill=(79, 227, 210, 255))
    d.rounded_rectangle([8, 14, 56, 58], 12, fill=(20, 40, 50, 255), outline=(79, 227, 210, 255), width=4)
    d.ellipse([18, 28, 28, 38], fill=(0, 255, 102, 255))
    d.ellipse([36, 28, 46, 38], fill=(0, 255, 102, 255))
    d.rounded_rectangle([20, 44, 44, 50], 3, fill=(79, 227, 210, 255))
    im.save(robo)
    q = TMP / "interrogacao.png"                # "?" próprio (NÃO é o ping da Riot)
    im = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([6, 6, 144, 144], fill=(255, 210, 60, 255), outline=(20, 10, 0, 255), width=8)
    f = ImageFont.truetype(str(FONTE), 110)
    d.text((75, 78), "?", font=f, fill=(20, 10, 0, 255), anchor="mm")
    im.save(q)
    chat = TMP / "card_chat.png"                # card do chat real (texto da gravação, sem nick do jogador)
    im = Image.new("RGBA", (940, 170), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 939, 169], 26, fill=(10, 14, 22, 215), outline=(90, 160, 255, 255), width=4)
    f1 = ImageFont.truetype(str(FONTE), 40)
    f2 = ImageFont.truetype(str(FONTE), 44)
    f3 = ImageFont.truetype(str(FONTE), 32)
    d.text((28, 16), "[Todos] Kayn (aliado):", font=f1, fill=(110, 180, 255, 255))
    d.text((28, 66), "GP IS LOSING AGAINST RYLAY YORICK MAN", font=f2, fill=(255, 255, 255, 255))
    d.text((28, 122), "(o nosso GP tá perdendo pro Yorick)", font=f3, fill=(200, 200, 210, 255))
    im.save(chat)
    selo = TMP / "selo_rito.png"                # pílula "RITO IA" (as barras de áudio entram por cima, ao vivo)
    im = Image.new("RGBA", (470, 84), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 469, 83], 42, fill=(8, 20, 28, 225), outline=(0, 229, 255, 255), width=4)
    rb = Image.open(robo).resize((56, 56))
    im.alpha_composite(rb, (18, 14))
    d.text((88, 42), "RITO IA", font=ImageFont.truetype(str(FONTE), 46), fill=(0, 229, 255, 255), anchor="lm")
    im.save(selo)
    return g, torre, robo, q, chat, selo


# ------------------------------------------------------------------ vídeo
def render(S, q):
    dest = TMP / f"{S['id']}.mp4"
    if S["id"] == "f1":   # cartaz da DERROTA (mesma composição da V2.1); a janelinha salta quando o Rito começa
        dest = TMP / "f1.mp4"
        if not dest.exists():
            ja, jd, dur = 1730.40, 2.0, S["dur"]
            m, bd = v21.mascaras(400)
            ins = ["-ss", f"{ja:.3f}", "-t", f"{jd:.3f}", "-i", V, "-ss", f"{1746.35 - 1.5 + CAM:.3f}", "-t", f"{dur:.3f}", "-i", C,
                   "-loop", "1", "-i", m, "-loop", "1", "-i", bd]
            pf, pos, ini = v21.pip_filtro(1, 2, 3, 340, 1330, 400, 1.5, "pop", dur)
            f = (f"[0:v]fps={FPS},tpad=stop_mode=clone:stop_duration={dur - jd:.3f},split[s0][s1];[s0]{v21.CARTAZ_BG}[bg];"
                 f"[s1]{v21.CARTAZ_FG_DIN}[fg];[bg][fg]overlay=0:0[g];{pf};[g][pip]overlay={pos}:eval=frame:enable='gte(t,{ini})'[v]")
            run(["ffmpeg", "-hide_banner", "-y", *ins, "-filter_complex", f, "-map", "[v]", "-an", *ENC, "-t", f"{dur:.3f}", dest])
        return dest
    if dest.exists():
        return dest
    a, d, dur = S["a"], S["dur"], S["dur"]
    jogo = v21.corte_jogo(S)
    ins = ["-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", V]
    if S["id"] == "d1":     # desfoque do jogo no "DIFÍCIL" (entra e sai em ~0,12 s) + a janelinha da V2.1
        b0, b1 = BLUR[0] - a, BLUR[1] - a
        m, bd = v21.mascaras(400)
        ins += ["-ss", f"{a + CAM:.3f}", "-t", f"{dur:.3f}", "-i", C, "-loop", "1", "-i", m, "-loop", "1", "-i", bd]
        pf, pos, ini = v21.pip_filtro(1, 2, 3, 640, 1490, 400, 0.0, "pop", dur)
        f = (f"[0:v]{jogo},fps={FPS},split[g0][g1];[g1]boxblur=10:2,format=rgba,"
             f"fade=t=in:st={b0}:d=0.08:alpha=1,fade=t=out:st={b1 - 0.10}:d=0.10:alpha=1[gb];"
             f"[g0][gb]overlay=0:0:enable='between(t,{b0},{b1})'[g];{pf};[g][pip]overlay={pos}:eval=frame[v]")
    elif S["id"] == "b1":   # sem webcam: o contador, a fala do Rito e o chat real já bastam
        f = f"[0:v]{jogo},fps={FPS}[v]"
    else:                   # b2: "espiadinha" — rosto fechado (1,8x), inclinado -12°, entra rápido pela direita, "?" pisca
        ins += ["-ss", f"{a + CAM:.3f}", "-t", f"{dur:.3f}", "-i", C, "-loop", "1", "-i", q]
        k = f"min(1,t/0.16)"
        f = (f"[0:v]{jogo},fps={FPS}[g];"
             f"[1:v]crop=600:600:580:300,scale=620:620:flags=lanczos,format=rgba,"
             f"pad=680:680:30:30:color=white@1,rotate=-12*PI/180:ow=800:oh=800:c=none,fps={FPS}[pk];"
             f"[2:v]format=rgba,fps={FPS}[qq];"
             f"[g][pk]overlay=x='1080-(1080-230)*{k}':y=470:eval=frame[g2];"
             f"[g2][qq]overlay=x=120:y=400:enable='between(t,0.25,0.55)+between(t,0.75,1.05)+gte(t,1.25)'[v]")   # "?" pisca 2x e fica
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
            x = v21.fade(v21.extrair(tipo, a, b), 25) * (v21.db(item[3]) if len(item) > 3 else 1.0)
            x = x[: n - j]
            dial[j:j + len(x)] += x
    p = v21.COMUM / "musica_bruta.wav"
    m = v21.ler_wav(p)
    m = np.pad(m, ((0, max(0, n - len(m))), (0, 0)))[:n].copy()
    base = v21.db(-15)
    f1 = SEG["f1"]["t0"]
    g = v21.env([(0, base), (f1 - 0.02, base), (f1, 0), (TOTAL, 0)], n)          # DERROTA: música cortada de vez
    duck = np.ones(n, np.float32)
    for sid, s0, s1 in [("d1", 1305.1, 1309.6), ("b1", 1653.5, 1658.9), ("b2", 1662.0, 1664.0), ("f1", 1746.35, 1749.35)]:
        duck[int(SR * (T(sid, s0) - 0.08)):int(SR * (T(sid, s1) + 0.15))] = v21.db(-7)
    m = m * (g * v21.media_movel(duck, int(SR * 0.12)))[:, None]
    s = np.zeros(n, np.float32)

    def por(x, t_, vol):
        i = int(SR * t_)
        x = np.asarray(x, np.float32)[: n - i]
        s[i:i + len(x)] += x * vol

    tt = np.arange(int(SR * 0.22)) / SR                                  # impacto grave + clique a cada subida do contador
    f = 95 * np.exp(-tt * 9) + 45
    imp = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 14) * np.minimum(1, tt * 500)
    imp[: int(SR * 0.012)] += np.random.default_rng(3).standard_normal(int(SR * 0.012)) * 0.35
    for k_, t_ in enumerate(PASSOS):
        por(imp, t_, 0.55 + 0.1 * k_)
    tt = np.arange(int(SR * 0.09)) / SR                                  # notificação leve do card de chat
    por((np.sin(2 * np.pi * 988 * tt) + 0.6 * np.sin(2 * np.pi * 1318 * tt)) * np.exp(-tt * 35), T("b1", CHAT[0]), 0.16)
    sys.path.insert(0, str(RAIZ / "scripts"))
    import sfx_din                                                        # whoosh sintetizado na entrada da espiadinha
    por(sfx_din.whoosh(0.30), SEG["b2"]["t0"] - 0.05, 0.45)
    tt = np.arange(int(SR * 0.42)) / SR                                  # ping "?" SINTETIZADO (duas notas subindo, timbre metálico)
    nota = np.where(tt < 0.11, 1046.5, 1568.0)
    ping = (np.sin(2 * np.pi * np.cumsum(nota) / SR) + 0.35 * np.sin(2 * np.pi * np.cumsum(nota * 2.01) / SR))
    ping *= np.where(tt < 0.11, np.exp(-tt * 18), np.exp(-(tt - 0.11) * 9)) * np.minimum(1, tt * 800)
    por(ping, SEG["b2"]["t0"] + 0.25, 0.30)
    # sem "ding": na DERROTA ficam só o som do jogo e a voz do Rito
    mix = dial + m + np.stack([s, s], axis=1)
    v21.gravar_wav(TMP / "dialogo.wav", dial)                           # para as barras do selo do Rito
    bruto = TMP / "mix_bruto.wav"
    v21.gravar_wav(bruto, mix * 0.8)
    r = run(["ffmpeg", "-hide_banner", "-i", bruto, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    js = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    final = TMP / "mix_final.wav"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", bruto, "-af",
         f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
         f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true", "-ar", str(SR), final])
    return final


# ------------------------------------------------------------------ textos: sombra difusa + cor por significado
VERDE, VERMELHO = r"{\c&H66FF00&}", r"{\c&H4646FF&}"     # #00FF66 otimismo do Rito · #FF4646 dor/derrota
FALAS = [  # (seg, texto, ini, fim, estilo, anima)  {G}=verde {R}=vermelho {/}=volta
    ("d1", "É muito {R}DIFÍCIL{/}", 1305.10, 1307.55, "Bruno", True),
    ("d1", "jogar LoL,", 1307.55, 1308.45, "Bruno", False),
    ("d1", "meu Deus.", 1308.45, 1309.60, "Bruno", False),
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
Y = {"d1": 1380, "b1": 1380, "b2": 1380, "f1": 1150}     # gameplay: altura única; DERROTA: abaixo do CONTINUAR


def gerar_ass():
    L = ["[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\nScaledBorderAndShadow: yes\n",
         "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
         "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
         "Style: Bruno,Impact,157,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,8,0,5,40,40,0,1",
         "Style: Rito,Impact,157,&H00FFE500,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,8,0,5,40,40,0,1",
         "Style: Sombra,Impact,157,&H00000000,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,9,0,5,40,40,0,1",
         "Style: Placar,Anton,58,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,6,0,4,0,0,0,1",
         "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    pop = r"{\fscx82\fscy82\t(0,90,0.5,\fscx100\fscy100)}"

    def ev(a, b, st, txt, layer=1):
        L.append(f"Dialogue: {layer},{v21.ts(a)},{v21.ts(b)},{st},,0,0,0,,{txt}")

    for sid, txt, s0, s1, st, anima in FALAS:
        a, b = T(sid, s0), T(sid, s1)
        base = r"{\c&HFFFFFF&}" if st == "Bruno" else r"{\c&HFFE500&}"     # Rito em ciano #00E5FF
        txt = txt.upper()                                                 # CAIXA ALTA (as marcas {G}{R}{/} não mudam)
        corpo = txt.replace("{G}", VERDE).replace("{R}", VERMELHO).replace("{/}", base)
        limpo = txt.replace("{G}", "").replace("{R}", "").replace("{/}", "")
        larg = ImageFont.truetype(str(FONTE_LEG), 157).getlength(limpo) + 16   # + contorno
        tam = 157 if larg <= 810 else int(157 * 810 / larg)                    # no máximo ~75% da largura
        an = pop if anima else r"{\fad(40,0)}"
        # sombra difusa: texto preto deslocado (+4,+10), borrado, alfa ~210
        ev(a, b, "Sombra", rf"{{\pos({540 + 5},{Y[sid] + 12})\fs{tam}\blur9\alpha&H1E&}}" + an + limpo, 0)
        ev(a, b, st, rf"{{\pos(540,{Y[sid]})\fs{tam}}}" + an + corpo, 1)
    # placar com ícones (ícones entram por overlay de PNG; aqui só os números/textos) — janelas: b1 (rolando) e f1 (arremate)
    yb = 222
    janelas = [(SEG["b1"]["t0"], ROLA[-1] + 1.4, [(PASSOS[0], "3"), (PASSOS[1], "6"), (PASSOS[2], "8")]),
               (SEG["f1"]["t0"], TOTAL, [(SEG["f1"]["t0"], r"11 {\c&H4AD8FF&\fs44}+ NEXUS")])]
    for j0, j1, valores in janelas:
        cortes = sorted({j0, j1, *[t_ for t_, _ in valores]})
        for a, b in zip(cortes, cortes[1:]):
            atual = [v for t_, v in valores if t_ <= a + 1e-6][-1]
            muda = any(abs(t_ - a) < 1e-6 for t_, _ in valores)        # toda entrada/subida pulsa (e tem som)
            if muda:   # pulso 1,0 → 1,45 → 1,0 em 350 ms + tremor horizontal ±6 px
                for i, dx in enumerate((6, -6, 5, -5, 3, 0)):
                    s0_, s1_ = a + i * 0.05, min(b, a + (i + 1) * 0.05) if i < 5 else b
                    esc = 145 - i * 9 if i < 5 else 100
                    ev(s0_, s1_, "Placar", rf"{{\pos({800 + dx},{yb})\fscx{esc}\fscy{esc}\c&H4646FF&}}" + atual, 3)
            else:
                ev(a, b, "Placar", rf"{{\pos(800,{yb})\c&H4646FF&}}" + atual, 3)
        tg = T_GALERA
        partes = [(j0, j1, "")] if j1 < TOTAL else [(j0, tg, ""), (tg, TOTAL, r"\t(0,140,\fscx125\fscy125)\t(140,380,\fscx100\fscy100)")]
        for a, b, fx in partes:
            ev(a, b, "Placar", rf"{{\pos(800,{yb + 84}){fx}\c&H66FF00&}}100%", 3)
    (TMP / "textos.ass").write_text("\n".join(L) + "\n", encoding="utf-8")
    return janelas


def barras(falas_rito):
    """5 barras verdes/ciano que seguem o volume real da faixa de diálogo nos trechos do Rito (PNG por quadro, transparente fora)."""
    pasta = TMP / "barras"
    pasta.mkdir(exist_ok=True)
    dial = v21.ler_wav(TMP / "dialogo.wav").mean(axis=1)
    n_q = int(TOTAL * FPS) + 2
    rng = np.random.default_rng(11)
    fases = rng.uniform(0, 6.28, 5)
    vazio = Image.new("RGBA", (150, 52), (0, 0, 0, 0))
    ref = None
    for k in range(n_q):
        t_ = k / FPS
        dentro = any(a <= t_ <= b for a, b in falas_rito)
        dest = pasta / f"{k:05d}.png"
        if not dentro:
            vazio.save(dest) if ref is None else dest.write_bytes(ref)
            if ref is None:
                ref = dest.read_bytes()
            continue
        i0, i1 = int((t_ - 0.03) * SR), int((t_ + 0.03) * SR)
        v = float(np.sqrt(np.mean(dial[max(0, i0):i1] ** 2)) + 1e-9)
        nivel = min(1.0, max(0.0, (20 * np.log10(v) + 45) / 30))
        im = Image.new("RGBA", (150, 52), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for j in range(5):
            h = 6 + 44 * nivel * (0.55 + 0.45 * np.sin(t_ * 17 + fases[j]) ** 2)
            x0 = 8 + j * 28
            cor = (0, 255, 102, 255) if j % 2 == 0 else (0, 229, 255, 255)
            d.rounded_rectangle([x0, 26 - h / 2, x0 + 16, 26 + h / 2], 6, fill=cor)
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
    ass = (TMP / "textos.ass").as_posix().replace(":", "\\:")
    pf_ = TMP / "fontes"
    pf_.mkdir(exist_ok=True)
    for src in (FONTE, FONTE_LEG):
        (pf_ / src.name).write_bytes(src.read_bytes())
    fd = pf_.as_posix().replace(":", "\\:")
    en_ic = "+".join(f"between(t,{j0:.2f},{j1:.2f})" for j0, j1, _ in janelas)
    c0, c1 = T("b1", CHAT[0]), T("b1", CHAT[1])
    sobe = f"if(lt(t-{c0},0.18),1920-(1920-920)*(t-{c0})/0.18,920)"
    falas_rito = [(T("b1", 1653.45), T("b1", 1658.95)), (T("f1", 1746.30), T("f1", 1749.35))]
    en_selo = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in falas_rito)
    dest = OUT / "teste_curto_rito.mp4"
    run(["ffmpeg", "-hide_banner", "-y", "-i", bruto, "-i", audio, "-loop", "1", "-i", g, "-loop", "1", "-i", torre, "-loop", "1", "-i", robo,
         "-loop", "1", "-i", chat, "-loop", "1", "-i", selo, "-framerate", str(FPS), "-i", barras(falas_rito) / "%05d.png", "-filter_complex",
         f"[0:v][2:v]overlay=0:1420:shortest=1[a1];"
         f"[a1][3:v]overlay=700:{222 - 32}:enable='{en_ic}'[a2];[a2][4:v]overlay=700:{306 - 32}:enable='{en_ic}'[a3];"
         f"[a3][5:v]overlay=x=70:y='{sobe}':eval=frame:enable='between(t,{c0},{c1})'[a4];"
         f"[7:v]format=rgba[ondas];"
         f"[a4][6:v]overlay=305:1216:enable='{en_selo}'[a5];[a5][ondas]overlay=605:1232:enable='{en_selo}'[a4b];"
         f"[a4b]subtitles='{ass}':fontsdir='{fd}'[v]",
         "-map", "[v]", "-map", "1:a", *ENC, "-c:a", "aac", "-b:a", "256k", "-t", f"{TOTAL:.3f}", "-movflags", "+faststart", dest])
    leve = OUT / "celular_teste_curto_rito.mp4"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", dest, "-vf", "scale=720:1280", "-c:v", "libx264", "-crf", "26",
         "-preset", "medium", "-c:a", "aac", "-b:a", "128k", leve])
    print(dest, leve)


if __name__ == "__main__":
    main()
