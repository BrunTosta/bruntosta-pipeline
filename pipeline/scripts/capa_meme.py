"""Capa estilo "NEM CLICOU!" (referência do Bruno, 17/11): texto amarelo gigante com contorno preto à esquerda, personagem
grande à direita com contorno branco, fundo cinza-azulado de nuvens, triângulo amarelo no canto.
O personagem é o PRÓPRIO Bruno (recorte da webcam, só o rosto/corpo dele) com efeito de desenho (OpenCV), sem arte de terceiros.
Uso: .venv\\Scripts\\python.exe scripts\\capa_meme.py <cam.mp4> <segundo> "<LINHA1>" "<LINHA2>" <saida.jpg>
"""
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1280, 720
ANTON = str(Path(__file__).resolve().parent.parent / "assets" / "fonts" / "Anton-Regular.ttf")
CROP = (300, 30, 900, 1050)    # x, y, w, h na webcam 1920x1080: só o Bruno (o sofá fica fora)


def quadro(cam, t):
    x, y, w, h = CROP
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", cam, "-frames:v", "1", "-vf", f"crop={w}:{h}:{x}:{y}",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(h, w, 3)


def desenho(rgb):
    """Visual de ilustração: suaviza mantendo bordas + cores chapadas + traço escuro nas bordas."""
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    lis = cv2.edgePreservingFilter(bgr, flags=1, sigma_s=60, sigma_r=0.45)
    lis = cv2.stylization(lis, sigma_s=40, sigma_r=0.35)
    z = (lis // 24) * 24 + 12                                   # cores chapadas
    cinza = cv2.medianBlur(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), 7)
    bordas = cv2.adaptiveThreshold(cinza, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 11, 6)
    out = cv2.bitwise_and(z.astype(np.uint8), z.astype(np.uint8), mask=bordas)
    hsv = cv2.cvtColor(out, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.35, 0, 255)          # cores mais vivas
    hsv[..., 2] = np.clip(hsv[..., 2] * 1.08, 0, 255)
    return cv2.cvtColor(cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR), cv2.COLOR_BGR2RGB)


def fundo():
    rng = np.random.default_rng(5)
    ruido = rng.random((18, 32)).astype(np.float32)
    nuvem = cv2.resize(ruido, (W, H), interpolation=cv2.INTER_CUBIC)
    nuvem = cv2.GaussianBlur(nuvem, (0, 0), 40)
    nuvem = (nuvem - nuvem.min()) / (nuvem.max() - nuvem.min())
    yy = np.linspace(0, 1, H)[:, None]
    base = np.stack([88 + 60 * nuvem - 25 * yy, 98 + 60 * nuvem - 20 * yy, 118 + 62 * nuvem - 10 * yy], axis=2)
    luz = np.exp(-(((np.arange(W)[None, :] - 900) / 520) ** 2 + ((np.arange(H)[:, None] - 330) / 380) ** 2))
    base += 70 * luz[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")


def texto(img, linhas):
    d = ImageDraw.Draw(img)
    tam = 210
    f = ImageFont.truetype(ANTON, tam)
    while max(d.textlength(l, font=f) for l in linhas) > 640:
        tam -= 6
        f = ImageFont.truetype(ANTON, tam)
    camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dc = ImageDraw.Draw(camada)
    y = (H - len(linhas) * tam * 1.02) / 2 + 10
    for l in linhas:
        dc.text((54, y), l, font=f, fill=(255, 232, 0, 255), stroke_width=16, stroke_fill=(0, 0, 0, 255))
        y += tam * 1.02
    sombra = camada.split()[3].point(lambda a: 255 if a > 0 else 0)
    sombra_img = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sombra_img.putalpha(sombra.filter(ImageFilter.GaussianBlur(10)).point(lambda a: int(a * 0.7)))
    img.alpha_composite(sombra_img, (10, 12))
    img.alpha_composite(camada.rotate(3, resample=Image.BICUBIC, center=(330, 360)))


def capa(cam, t, linhas, destino):
    from rembg import new_session, remove
    rgb = quadro(cam, t)
    rgba = np.array(remove(Image.fromarray(rgb), session=new_session("birefnet-portrait")))
    alfa = rgba[..., 3]
    arte = np.dstack([desenho(rgb), alfa])
    pessoa = Image.fromarray(arte, "RGBA")
    esc = 860 / pessoa.height
    pessoa = pessoa.resize((int(pessoa.width * esc), 860), Image.LANCZOS)
    # contorno branco grosso + fino preto (adesivo)
    a = pessoa.split()[3]
    branco = Image.new("RGBA", pessoa.size, (255, 255, 255, 0))
    branco.putalpha(a.filter(ImageFilter.MaxFilter(25)))
    preto = Image.new("RGBA", pessoa.size, (0, 0, 0, 0))
    preto.putalpha(a.filter(ImageFilter.MaxFilter(33)))
    img = fundo()
    x0 = W - pessoa.width + 60
    for camada in (preto, branco, pessoa):
        img.alpha_composite(camada, (x0, H - 820))
    texto(img, linhas)
    d = ImageDraw.Draw(img)
    d.polygon([(W - 110, 0), (W, 0), (W, 110)], fill=(255, 226, 0, 255))
    img.convert("RGB").save(destino, quality=94)
    return destino


def adesivo(p, branco=22, preto=30):
    a = p.split()[3]
    m = preto + 6
    tela = Image.new("RGBA", (p.width + 2 * m, p.height + 2 * m), (0, 0, 0, 0))
    a2 = Image.new("L", tela.size, 0)
    a2.paste(a, (m, m))
    for cor, r in (((0, 0, 0), preto), ((255, 255, 255), branco)):
        c = Image.new("RGBA", tela.size, cor + (0,))
        c.putalpha(a2.filter(ImageFilter.MaxFilter(r | 1)))
        tela.alpha_composite(c)
    tela.alpha_composite(p, (m, m))
    return tela


def capa_campeao(cam, t, linhas, destino, campeao="Veigar"):
    """Campeão da partida GRANDE à direita (recorte da splash oficial) + o Bruno em desenho na frente, embaixo."""
    from rembg import new_session, remove
    sess = new_session("birefnet-portrait")
    raiz = Path(__file__).resolve().parent.parent
    sp = remove(Image.open(raiz / "assets" / "lol" / "splash" / f"{campeao}_0.jpg").convert("RGB"), session=sess)
    sp = sp.crop(sp.getbbox())
    sp = sp.resize((int(sp.width * 760 / sp.height), 760), Image.LANCZOS)
    rgb = quadro(cam, t)
    alfa = np.array(remove(Image.fromarray(rgb), session=sess))[..., 3]
    eu = Image.fromarray(np.dstack([desenho(rgb), alfa]))
    eu = eu.crop(eu.getbbox())
    eu = eu.resize((int(eu.width * 470 / eu.height), 470), Image.LANCZOS)
    img = fundo()
    brilho = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(brilho).ellipse([640, 40, 1300, 760], fill=(150, 70, 255, 120))
    img.alpha_composite(brilho.filter(ImageFilter.GaussianBlur(90)))
    a = adesivo(sp, 20, 28)
    img.alpha_composite(a, (W - a.width + 80, H - a.height + 90))
    b = adesivo(eu, 18, 26)
    img.alpha_composite(b, (560, H - b.height + 40))
    texto(img, linhas)
    ImageDraw.Draw(img).polygon([(W - 110, 0), (W, 0), (W, 110)], fill=(255, 226, 0, 255))
    img.convert("RGB").save(destino, quality=94)
    return destino


if __name__ == "__main__":
    if len(sys.argv) > 6 and sys.argv[6] == "--campeao":
        capa_campeao(sys.argv[1], float(sys.argv[2]), [sys.argv[3], sys.argv[4]], sys.argv[5])
    else:
        capa(sys.argv[1], float(sys.argv[2]), [sys.argv[3], sys.argv[4]], sys.argv[5])
