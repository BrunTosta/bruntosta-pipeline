"""Capas v2 (13/11) — no estilo das referências que o Bruno mandou (capas feitas com IA do YouTube/Gemini).

Pouca coisa na tela, tudo grande:
- fundo: quadro da jogada MUITO desfocado e escuro + brilho roxo/ciano + vinheta;
- o Bruno RECORTADO (rembg, modelo birefnet-portrait, local) à direita, com luz de contorno ciano;
- 2 linhas gigantes na fonte Anton (assets/fonts), amarelo com contorno preto e sombra;
- placa embaixo à esquerda: ícone do campeão com brilho roxo + KDA + até 2 itens finais reais (Data Dragon).
Nada inventado: KDA, itens e campeão vêm da Riot; o rosto e o quarto são do Bruno.

Uso: capa_v2.capa(rosto=(cam, s), linhas=["MORRI 15 VEZES", "E GANHEI?"], fundo=(video, s), campeao="Veigar",
                  kda="12/15/9", itens=["3089", "3135"], destino="saida/x.jpg")
"""
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
ANTON = str(RAIZ / "assets" / "fonts" / "Anton-Regular.ttf")
SEGOE = "C:/Windows/Fonts/seguibl.ttf"
LOL = RAIZ / "assets" / "lol"
W, H = 1280, 720
AMARELO = (255, 224, 20)
_sessao = None


def quadro(video, t):
    tmp = Path(tempfile.mkdtemp()) / "q.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", str(tmp)],
                   check=True)
    return Image.open(tmp).convert("RGB")


def recorte(img):
    global _sessao
    from rembg import new_session, remove
    if _sessao is None:
        _sessao = new_session("birefnet-portrait")
    out = remove(img, session=_sessao)
    return out.crop(out.getbbox())


def brilho(alfa, raio, cor, forca=1.0):
    g = alfa.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(raio))
    g = g.point(lambda v: min(255, int(v * forca)))
    camada = Image.new("RGBA", alfa.size, cor + (0,))
    camada.putalpha(g)
    return camada


def texto_grande(tela, linhas, x, y, largura):
    d = ImageDraw.Draw(tela)
    for i, s in enumerate(linhas[:2]):
        t = 200 if i == 0 else 170
        while t > 60 and ImageFont.truetype(ANTON, t).getlength(s) > largura:
            t -= 6
        f = ImageFont.truetype(ANTON, t)
        # sombra
        sombra = Image.new("RGBA", tela.size, (0, 0, 0, 0))
        ImageDraw.Draw(sombra).text((x + 8, y + 10), s, font=f, fill=(0, 0, 0, 200), stroke_width=12,
                                     stroke_fill=(0, 0, 0, 200))
        tela.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(6)))
        d.text((x, y), s, font=f, fill=AMARELO if i == 0 else (255, 255, 255), stroke_width=11,
               stroke_fill=(10, 10, 10))
        y = d.textbbox((x, y), s, font=f, stroke_width=11)[3] - 4
    return y


def placa(tela, campeao, kda, itens, x, y):
    d = ImageDraw.Draw(tela)
    ic = LOL / f"{campeao.lower().replace(' ', '')}.png"
    tam = 128
    # brilho roxo atrás do ícone
    glow = Image.new("RGBA", (tam + 120, tam + 120), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([30, 30, tam + 90, tam + 90], fill=(170, 60, 255, 230))
    tela.alpha_composite(glow.filter(ImageFilter.GaussianBlur(26)), (x - 60, y - 60))
    f = ImageFont.truetype(ANTON, 76)
    larg_kda = int(f.getlength(kda)) + 60
    pw = tam // 2 + larg_kda + 24 + len(itens) * 104
    d.rounded_rectangle([x + tam // 2, y + 14, x + tam // 2 + pw, y + tam - 14], radius=16, fill=(12, 14, 28, 235),
                        outline=(214, 170, 80), width=4)
    d.text((x + tam + 22, y + 18), kda, font=f, fill=(235, 225, 200))
    ix = x + tam + 22 + larg_kda
    for it in itens:
        p = LOL / "itens" / f"{it}.png"
        if p.exists():
            im = Image.open(p).convert("RGBA").resize((84, 84), Image.LANCZOS)
            d.rectangle([ix - 4, y + tam // 2 - 46, ix + 88, y + tam // 2 + 46], fill=(255, 255, 255, 255))
            tela.alpha_composite(im, (ix, y + tam // 2 - 42))
            ix += 104
    if ic.exists():
        icone = Image.open(ic).convert("RGBA").resize((tam, tam), Image.LANCZOS)
        m = Image.new("L", (tam, tam), 0)
        ImageDraw.Draw(m).ellipse([0, 0, tam - 1, tam - 1], fill=255)
        icone.putalpha(m)
        aro = Image.new("RGBA", (tam + 12, tam + 12), (0, 0, 0, 0))
        ImageDraw.Draw(aro).ellipse([0, 0, tam + 11, tam + 11], fill=(214, 170, 80, 255))
        tela.alpha_composite(aro, (x - 6, y - 6))
        tela.alpha_composite(icone, (x, y))


def capa(rosto, linhas, fundo, destino, campeao="Veigar", kda=None, itens=(), cor_luz=(0, 220, 255),
         etiqueta=None, fundo_desfoque=16, fundo_brilho=0.42, vinheta=0.75):
    # fundo
    bg = quadro(*fundo).resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(fundo_desfoque))
    bg = ImageEnhance.Brightness(ImageEnhance.Color(bg).enhance(1.3)).enhance(fundo_brilho).convert("RGBA")
    luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dl = ImageDraw.Draw(luz)
    dl.ellipse([-300, -200, 650, 650], fill=(150, 40, 255, 120))
    dl.ellipse([700, 80, 1600, 900], fill=cor_luz + (90,))
    bg.alpha_composite(luz.filter(ImageFilter.GaussianBlur(120)))
    vin = Image.radial_gradient("L").resize((W, H)).point(lambda v: int(min(255, v * 1.1)))
    bg = Image.composite(Image.new("RGBA", (W, H), (0, 0, 0, 255)), bg, vin.point(lambda v: int(v * vinheta)))
    tela = bg
    # pessoa recortada com luz de contorno
    p = recorte(quadro(*rosto))
    esc = H * 0.98 / p.height       # rosto sempre do mesmo tamanho; o que passar sai pela borda direita
    p = p.resize((int(p.width * esc), int(p.height * esc)), Image.LANCZOS)
    p = ImageEnhance.Contrast(ImageEnhance.Brightness(p).enhance(1.06)).enhance(1.1)
    margem = 40
    grande = Image.new("RGBA", (p.width + 2 * margem, p.height + 2 * margem), (0, 0, 0, 0))
    grande.paste(p, (margem, margem))
    alfa = grande.split()[-1]
    # centro da cabeça = centro de massa do recorte nos 35 % de cima → fica a 77 % da largura da capa
    import numpy as np
    topo = np.array(alfa)[: int(grande.height * 0.35)].astype(float)
    cols = topo.sum(axis=0)
    cx = float((cols * np.arange(len(cols))).sum() / max(1.0, cols.sum()))
    px = int(W * 0.77 - cx)
    py = H - grande.height + margem + 12
    tela.alpha_composite(brilho(alfa, 22, cor_luz, 1.6), (px, py))
    tela.alpha_composite(brilho(alfa, 4, (255, 255, 255), 2.0), (px, py))
    tela.alpha_composite(grande, (px, py))
    # etiqueta pequena (série / tema)
    y = 34
    d = ImageDraw.Draw(tela)
    if etiqueta:
        f = ImageFont.truetype(SEGOE, 34)
        lw = int(f.getlength(etiqueta)) + 40
        d.rounded_rectangle([40, y, 40 + lw, y + 54], radius=27, fill=(240, 240, 240, 255))
        d.text((60, y + 5), etiqueta, font=f, fill=(20, 20, 20))
        y += 70
    texto_grande(tela, linhas, 40, y, int(W * 0.60))
    if kda:
        placa(tela, campeao, kda, list(itens)[:2], 60, H - 178)
    tela.convert("RGB").save(destino, quality=93)
    return destino
