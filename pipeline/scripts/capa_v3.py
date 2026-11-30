"""Capas v3 (13/11) — estilo "capa de IA" que o Bruno mandou (ChatGPT): linhas de velocidade azul/roxo, o Bruno
recortado à esquerda, texto de 3 linhas (Anton) com traço vermelho de pincel, o campeão recortado da splash oficial
no meio, cartão da jogada com seta e o evento REAL (ex.: DOUBLE KILL), sem logo da Riot e sem elo inventado.

Uso: capa_v3.capa(rosto=(cam, s), linhas=[...3], fundo_jogo=(video, s), evento="DOUBLE KILL!", destino=..., campeao="Veigar")
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capa_v2 as V2  # noqa: E402

W, H = 1280, 720
RAIZ = V2.RAIZ
SERIFA = "C:/Windows/Fonts/georgiab.ttf"


def fundo_velocidade(seed=7):
    random.seed(seed)
    bg = Image.new("RGBA", (W, H), (8, 10, 40, 255))
    luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(luz)
    d.ellipse([-200, -100, 700, 800], fill=(0, 140, 255, 150))
    d.ellipse([700, -200, 1500, 600], fill=(140, 50, 255, 150))
    bg.alpha_composite(luz.filter(ImageFilter.GaussianBlur(140)))
    linhas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dl = ImageDraw.Draw(linhas)
    cx, cy = W * 0.42, H * 0.5
    for _ in range(90):
        ang = random.uniform(0, 2 * math.pi)
        r0 = random.uniform(260, 420)
        r1 = r0 + random.uniform(250, 700)
        cor = random.choice([(80, 200, 255), (170, 110, 255), (255, 255, 255)])
        dl.line([(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)), (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))],
                fill=cor + (random.randint(60, 150),), width=random.randint(2, 6))
    bg.alpha_composite(linhas.filter(ImageFilter.GaussianBlur(1.2)))
    return bg


def pincel(tela, x0, y0, x1, espessura=34):
    random.seed(3)
    camada = Image.new("RGBA", tela.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    for k in range(9):
        dy = random.uniform(-espessura / 2, espessura / 2)
        d.line([(x0 + random.uniform(0, 30), y0 + dy), (x1 - random.uniform(0, 60), y0 + dy * 0.6 - 6)],
               fill=(230, 20, 30, 235), width=int(espessura * random.uniform(0.35, 0.7)))
    tela.alpha_composite(camada.filter(ImageFilter.GaussianBlur(0.8)))


def seta(tela, x0, y0, x1, y1):
    d = ImageDraw.Draw(tela)
    d.line([(x0, y0), ((x0 + x1) / 2 - 30, (y0 + y1) / 2 + 30), (x1, y1)], fill=(235, 25, 30), width=20, joint="curve")
    ang = math.atan2(y1 - ((y0 + y1) / 2 + 30), x1 - ((x0 + x1) / 2 - 30))
    pts = [(x1 + 34 * math.cos(ang), y1 + 34 * math.sin(ang)),
           (x1 + 30 * math.cos(ang + 2.4), y1 + 30 * math.sin(ang + 2.4)),
           (x1 + 30 * math.cos(ang - 2.4), y1 + 30 * math.sin(ang - 2.4))]
    d.polygon(pts, fill=(235, 25, 30))


def capa(rosto, linhas, fundo_jogo, evento, destino, campeao="Veigar"):
    tela = fundo_velocidade()
    # cartão da jogada (direita embaixo) com o evento real
    q = V2.quadro(*fundo_jogo)
    q = q.crop((q.width * 0.22, q.height * 0.08, q.width * 0.82, q.height * 0.8)).resize((460, 250), Image.LANCZOS)
    q = ImageEnhance.Color(q).enhance(1.3).convert("RGBA")
    cart = Image.new("RGBA", (476, 266), (90, 200, 255, 255))
    cart.alpha_composite(q, (8, 8))
    dc = ImageDraw.Draw(cart)
    f = ImageFont.truetype(SERIFA, 44)
    tw = dc.textlength(evento, font=f)
    dc.rounded_rectangle([238 - tw / 2 - 22, 98, 238 + tw / 2 + 22, 164], radius=10, fill=(10, 20, 45, 220),
                         outline=(120, 200, 255), width=3)
    dc.text((238 - tw / 2, 106), evento, font=f, fill=(240, 220, 160))
    cart = cart.rotate(-3, expand=True, resample=Image.BICUBIC)
    tela.alpha_composite(cart, (W - cart.width - 14, H - cart.height - 14))
    # campeão recortado da splash (meio, embaixo) com brilho roxo
    try:
        sp = V2.recorte(Image.open(RAIZ / "assets" / "lol" / "splash" / f"{campeao}_0.jpg").convert("RGB"))
        sp = sp.resize((int(sp.width * 330 / sp.height), 330), Image.LANCZOS)
        m = 30
        g = Image.new("RGBA", (sp.width + 2 * m, sp.height + 2 * m), (0, 0, 0, 0))
        g.paste(sp, (m, m))
        tela.alpha_composite(V2.brilho(g.split()[-1], 24, (170, 60, 255), 1.4), (400, H - g.height + 40))
        tela.alpha_composite(g, (400, H - g.height + 40))
    except Exception as e:  # noqa: BLE001
        print("campeão sem recorte:", e)
    seta(tela, 640, 700, 780, 590)
    # Bruno à esquerda
    p = V2.recorte(V2.quadro(*rosto))
    esc = H * 0.95 / p.height
    p = p.resize((int(p.width * esc), int(p.height * esc)), Image.LANCZOS)
    p = ImageEnhance.Contrast(p).enhance(1.12)
    import numpy as np
    m = 40
    g = Image.new("RGBA", (p.width + 2 * m, p.height + 2 * m), (0, 0, 0, 0))
    g.paste(p, (m, m))
    alfa = g.split()[-1]
    topo = np.array(alfa)[: int(g.height * 0.35)].astype(float).sum(axis=0)
    cx = float((topo * np.arange(len(topo))).sum() / max(1.0, topo.sum()))
    px, py = max(-m, int(W * 0.2 - cx)), H - g.height + m + 10
    tela.alpha_composite(V2.brilho(alfa, 22, (0, 200, 255), 1.7), (px, py))
    tela.alpha_composite(V2.brilho(alfa, 4, (255, 255, 255), 2.0), (px, py))
    tela.alpha_composite(g, (px, py))
    # texto 3 linhas à direita
    d = ImageDraw.Draw(tela)
    x, y, larg = int(W * 0.44), 16, int(W * 0.53)
    cores = [(255, 224, 20), (255, 255, 255), (255, 224, 20)]
    ult = None
    for i, s in enumerate(linhas[:3]):
        t = 128
        while t > 60 and ImageFont.truetype(V2.ANTON, t).getlength(s) > larg:
            t -= 6
        f = ImageFont.truetype(V2.ANTON, t)
        sombra = Image.new("RGBA", tela.size, (0, 0, 0, 0))
        ImageDraw.Draw(sombra).text((x + 7, y + 9), s, font=f, fill=(0, 0, 0, 210), stroke_width=12,
                                     stroke_fill=(0, 0, 0, 210))
        tela.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(5)))
        d.text((x, y), s, font=f, fill=cores[i], stroke_width=10, stroke_fill=(15, 10, 10))
        bb = d.textbbox((x, y), s, font=f, stroke_width=10)
        ult = bb
        y = bb[3] - 18
    if ult:
        pincel(tela, ult[0] + 10, ult[3] + 6, ult[2])
        d = ImageDraw.Draw(tela)
    tela.convert("RGB").save(destino, quality=93)
    return destino
