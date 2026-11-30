"""Animações por cima do vídeo longo (pedido do Bruno, 01/11): item fechado e página de runas.

Cada animação é uma pasta de PNGs transparentes (60 fps, f_000.png...) + um .wav de efeito sonoro gerado aqui
(sons sintetizados = sem direitos de autor). O editar.py põe-nas por cima com overlay e mistura o som.
  anim_item(icone, nome, pasta)            → moedas de ouro a cair + item a flutuar + "NOVO ITEM"
  anim_painel(fundo, icones, pasta)        → página de runas "atirada" para a tela, runas a aparecer uma a uma
"""
import math
import random
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FPS = 60
SR = 48000
FONTE = "C:/Windows/Fonts/impact.ttf"
OURO = (255, 215, 0)


# ---------------------------------------------------------------- curvas

def ease_out_back(x, s=1.70158):
    x = min(max(x, 0.0), 1.0) - 1
    return x * x * ((s + 1) * x + s) + 1


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = min(max(x, 0.0), 1.0)
    return x ** 3


def com_alpha(im, a):
    if a >= 1:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * max(a, 0))))
    return im


def colar(f, im, x, y):
    """alpha_composite que aceita posições fora da imagem (recorta o que sobra)."""
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + im.width, f.width), min(y + im.height, f.height)
    if x1 > x0 and y1 > y0:
        f.alpha_composite(im.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))


def escalar(im, s):
    s = max(s, 0.01)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)


# ---------------------------------------------------------------- sons

def gravar_wav(sinal, destino):
    sinal = np.clip(sinal / (np.abs(sinal).max() + 1e-9) * 0.8, -1, 1)
    est = np.repeat((sinal * 32767).astype(np.int16)[:, None], 2, axis=1)
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes(est.tobytes())
    return destino


def ping(freq, dur=0.35, decai=12.0):
    t = np.arange(int(SR * dur)) / SR
    parciais = [(1.0, 1.0), (2.76, 0.5), (5.4, 0.25), (8.9, 0.12)]  # moeda/metal: parciais inarmónicos
    return sum(a * np.sin(2 * np.pi * freq * m * t) * np.exp(-decai * m ** 0.5 * t) for m, a in parciais)


def som_moedas(dur=2.0, semente=1):
    """Chuva de moedas (pings curtos aleatórios) + 'ding' brilhante no fim do impacto."""
    rnd = random.Random(semente)
    s = np.zeros(int(SR * dur))
    for _ in range(26):
        t0 = rnd.uniform(0.05, 1.1)
        p = ping(rnd.uniform(2200, 3600), 0.25, rnd.uniform(14, 22)) * rnd.uniform(0.2, 0.5)
        i = int(t0 * SR)
        s[i:i + len(p)] += p[:len(s) - i]
    d = ping(1760, 1.2, 5) + 0.6 * ping(2637, 1.2, 6)  # o 'ding' de item comprado
    s[:len(d)] += d[:len(s)] * 0.9
    return s


def som_whoosh(dur=0.45):
    """Página a voar para a tela: ruído filtrado com subida de tom."""
    n = int(SR * dur)
    ruido = np.random.default_rng(3).standard_normal(n)
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    corte = np.linspace(0.02, 0.25, n)  # filtro passa-baixo que abre
    out, y = np.zeros(n), 0.0
    for i in range(n):
        y += corte[i] * (ruido[i] - y)
        out[i] = y
    return out * env


def som_pop(freq=900, dur=0.09):
    t = np.arange(int(SR * dur)) / SR
    f = freq * (1 + 1.5 * t / dur)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-30 * t)


# ---------------------------------------------------------------- moeda

def moeda(lado=44):
    im = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, lado - 1, lado - 1], fill=(184, 134, 11, 255))
    d.ellipse([3, 3, lado - 4, lado - 4], fill=(255, 205, 40, 255))
    d.ellipse([lado * 0.3, lado * 0.3, lado * 0.7, lado * 0.7], outline=(200, 150, 20, 255), width=2)
    d.ellipse([lado * 0.18, lado * 0.15, lado * 0.42, lado * 0.35], fill=(255, 250, 200, 220))  # brilho
    return im


def brilho_radial(lado, cor=OURO):
    """Halo dourado atrás do item."""
    y, x = np.mgrid[0:lado, 0:lado]
    r = np.hypot(x - lado / 2, y - lado / 2) / (lado / 2)
    a = np.clip(1 - r, 0, 1) ** 2 * 200
    arr = np.zeros((lado, lado, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2], arr[..., 3] = cor[0], cor[1], cor[2], a.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def raios(lado, n=12):
    im = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = lado / 2
    for k in range(n):
        a = 2 * math.pi * k / n
        d.polygon([(c, c), (c + c * math.cos(a - 0.09), c + c * math.sin(a - 0.09)),
                   (c + c * math.cos(a + 0.09), c + c * math.sin(a + 0.09))], fill=(255, 230, 120, 70))
    return im.filter(ImageFilter.GaussianBlur(3))


# ---------------------------------------------------------------- animação: item fechado

def anim_item(icone, nome, pasta, dur=3.2, semente=1):
    """Região 620x720 (posição sugerida x=50, y=150 no 1920x1080: meio-esquerda, longe do HUD)."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    W, H = 620, 720
    rnd = random.Random(semente)
    ico = Image.open(icone).convert("RGBA").resize((200, 200), Image.LANCZOS)
    moldura = Image.new("RGBA", (212, 212), OURO + (255,))
    moldura.alpha_composite(ico, (6, 6))
    halo, rai, sprite = brilho_radial(420), raios(460), moeda()
    f_peq, f_nome = ImageFont.truetype(FONTE, 40), ImageFont.truetype(FONTE, 54 if len(nome) < 20 else 40)
    texto = Image.new("RGBA", (W, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(texto)
    d.text((W // 2, 8), "NOVO ITEM", font=f_peq, fill=OURO, anchor="mt", stroke_width=3, stroke_fill="black")
    d.text((W // 2, 56), nome.upper(), font=f_nome, fill="white", anchor="mt", stroke_width=4, stroke_fill="black")
    cx, cy = W // 2, 300
    moedas = [{"x": rnd.uniform(40, W - 40), "y0": rnd.uniform(-260, -30), "vx": rnd.uniform(-60, 60),
               "t0": rnd.uniform(0.0, 1.0), "giro": rnd.uniform(6, 14), "fase": rnd.uniform(0, 6.28),
               "s": rnd.uniform(0.7, 1.25)} for _ in range(45)]
    n = int(dur * FPS)
    for k in range(n):
        t = k / FPS
        sai = ease_in((t - (dur - 0.4)) / 0.4)  # 0 → 1 nos últimos 0,4 s
        f = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        # raios a girar + halo a pulsar
        ent = ease_out(t / 0.35)
        r = rai.rotate(t * 40, resample=Image.BICUBIC)
        r = com_alpha(escalar(r, 0.6 + 0.4 * ent), ent * (1 - sai))
        colar(f, r, cx - r.width // 2, cy - r.height // 2)
        h = escalar(halo, (0.8 + 0.08 * math.sin(t * 8)) * ent)
        h = com_alpha(h, 1 - sai)
        colar(f, h, cx - h.width // 2, cy - h.height // 2)
        # item: cai de cima com ressalto, depois flutua
        s = ease_out_back(t / 0.45, 2.2) * (1 - 0.4 * sai)
        dy = (1 - ease_out(t / 0.45)) * -260 + (math.sin((t - 0.45) * 4.5) * 10 if t > 0.45 else 0)
        m = com_alpha(escalar(moldura, s), 1 - sai)
        colar(f, m, int(cx - m.width / 2), int(cy + dy - m.height / 2))
        # moedas: gravidade + giro (largura muda como uma moeda a rodar)
        for c in moedas:
            tc = t - c["t0"]
            if tc < 0:
                continue
            y = c["y0"] + 900 * tc * tc / 2 + 120 * tc
            if y > H:
                continue
            x = c["x"] + c["vx"] * tc
            larg = abs(math.cos(c["fase"] + c["giro"] * tc))
            sp = sprite.resize((max(2, int(44 * c["s"] * larg)), int(44 * c["s"])), Image.LANCZOS)
            sp = com_alpha(sp, min(1, (H - y) / 120) * (1 - sai))
            colar(f, sp, int(x - sp.width / 2), int(y))
        # texto entra da esquerda
        tx = (1 - ease_out_back((t - 0.25) / 0.4)) * -W if t > 0.25 else -W
        colar(f, com_alpha(texto, 1 - sai), int(tx), cy + 140)
        f.save(pasta / f"f_{k:03d}.png", compress_level=1)
    gravar_wav(som_moedas(dur, semente), pasta / "som.wav")
    return {"dir": str(pasta), "dur": dur, "x": 50, "y": 150}


# ---------------------------------------------------------------- animação: página de runas

def anim_painel(fundo, icones, pasta, dur=9.0, x=40, y=230):
    """fundo: painel sem ícones (RGBA). icones: [(imagem, (x, y))] na ordem em que aparecem.
    A página entra a voar da esquerda, rodada e pequena, e assenta com ressalto; os ícones aparecem um a um."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    M = 120  # margem para a rotação não cortar
    W, H = fundo.width + 2 * M, fundo.height + 2 * M
    atraso, t_ico = 0.55, 0.11  # quando começa o 1.º ícone e intervalo entre ícones
    n = int(dur * FPS)
    for k in range(n):
        t = k / FPS
        p = fundo.copy()
        for i, (im, (ix, iy)) in enumerate(icones):
            ti = t - atraso - i * t_ico
            if ti <= 0:
                continue
            s = ease_out_back(ti / 0.25, 3.0)
            e = escalar(im, s)
            p.alpha_composite(e, (int(ix + im.width / 2 - e.width / 2), int(iy + im.height / 2 - e.height / 2)))
            if ti < 0.12:  # flash branco ao aparecer
                fl = Image.new("RGBA", e.size, (255, 255, 255, int(180 * (1 - ti / 0.12))))
                p.alpha_composite(fl, (int(ix + im.width / 2 - e.width / 2), int(iy + im.height / 2 - e.height / 2)))
        ent = ease_out_back(t / 0.45, 1.4)
        sai = ease_in((t - (dur - 0.4)) / 0.4)
        ang = (1 - ease_out(t / 0.45)) * 25 - sai * 15
        esc = 0.5 + 0.5 * ent - 0.2 * sai
        pg = escalar(p, esc).rotate(ang, expand=True, resample=Image.BICUBIC)
        dx = (1 - ease_out(t / 0.45)) * -900 - sai * 900
        f = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        colar(f, com_alpha(pg, 1 - sai), int(W / 2 - pg.width / 2 + dx), int(H / 2 - pg.height / 2))
        f.save(pasta / f"f_{k:03d}.png", compress_level=1)
    # som: whoosh na entrada + um "pop" por ícone + whoosh na saída
    s = np.zeros(int(SR * dur))
    w = som_whoosh()
    s[:len(w)] += w
    for i in range(len(icones)):
        p = som_pop(700 + 60 * i) * 0.5
        a = int((atraso + i * t_ico) * SR)
        s[a:a + len(p)] += p[:len(s) - a]
    a = int((dur - 0.45) * SR)
    s[a:a + len(w)] += w[:len(s) - a] * 0.7
    gravar_wav(s, pasta / "som.wav")
    return {"dir": str(pasta), "dur": dur, "x": x - M, "y": y - M}
