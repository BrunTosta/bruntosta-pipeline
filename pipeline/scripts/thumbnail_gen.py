"""Capas automáticas (regra 3 do CLAUDE.md; 13/11: CTR em 1,8 %, "as capas estão muito fracas").

Composição 1280x720, pensada para ser lida no celular, em miniatura:
- fundo: splash art oficial do campeão (Data Dragon, assets/lol/splash/<Campeao>_0.jpg), escurecida à esquerda;
- print da jogada num cartão inclinado com borda branca (canto de baixo à esquerda);
- o rosto do Bruno RECORTADO do fundo (OpenCV GrabCut a partir do rosto detectado, sem modelo baixado), grande à
  direita, com contorno branco e brilho na cor do campeão;
- texto gigante de 2 linhas, no máximo ~3 palavras por linha (amarelo + branco, contorno grosso);
- selo com o dado real (KDA, dano) no cartão.

Uso (módulo): thumbnail_gen.capa(campeao, rosto=(video_cam, segundo), linhas=["32 KILLS", "3 VITÓRIAS"],
              selo="13/10/14 · 74K", jogo=(video, segundo), destino="saida/x_capa.jpg")
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
SPLASH = RAIZ / "assets" / "lol" / "splash"
FONTE = "C:/Windows/Fonts/seguibl.ttf"
CORES = {"veigar": (150, 90, 255), "missfortune": (255, 70, 90)}
W, H = 1280, 720


def quadro(video, t):
    tmp = Path(tempfile.mkdtemp()) / "q.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", str(tmp)],
                   check=True)
    return Image.open(tmp).convert("RGB")


def recortar_pessoa(img, rosto_rect=None):
    """GrabCut semeado pelo rosto: devolve RGBA só com a pessoa (cabeça + ombros).
    rosto_rect = (x, y, w, h) em pixels do quadro; sem ele, tenta o detector Haar (não existe no OpenCV 5) e, se
    não houver, usa o centro (webcam fixa da história de 12/11: rosto ~ 700–1300 x 330–880)."""
    a = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
    h, w = a.shape[:2]
    faces = []
    if rosto_rect is None and hasattr(cv2, "CascadeClassifier"):
        cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        faces = cas.detectMultiScale(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), 1.1, 6, minSize=(w // 12, w // 12))
    if rosto_rect is not None:
        fx, fy, fw, fh = rosto_rect
    elif len(faces):
        fx, fy, fw, fh = max(faces, key=lambda f: f[2] * f[3])
    else:
        fx, fy, fw, fh = int(w * 0.36), int(h * 0.31), int(w * 0.31), int(h * 0.5)
    # retângulo da pessoa: cabeça + headset + ombros
    x0, x1 = max(0, int(fx - 0.62 * fw)), min(w, int(fx + 1.62 * fw))
    y0, y1 = max(0, int(fy - 0.85 * fh)), h
    mask = np.full((h, w), cv2.GC_BGD, np.uint8)
    mask[y0:y1, x0:x1] = cv2.GC_PR_BGD
    mask[max(0, fy - int(0.2 * fh)):y1, int(fx - 0.15 * fw):int(fx + 1.15 * fw)] = cv2.GC_PR_FGD
    mask[fy:fy + fh, fx:fx + fw] = cv2.GC_FGD                      # rosto: certeza
    mask[min(h - 1, fy + int(1.6 * fh)):, int(fx - 0.3 * fw):int(fx + 1.3 * fw)] = cv2.GC_FGD  # peito
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    escala = 640 / w
    peq = cv2.resize(a, None, fx=escala, fy=escala)
    mpeq = cv2.resize(mask, (peq.shape[1], peq.shape[0]), interpolation=cv2.INTER_NEAREST)
    cv2.grabCut(peq, mpeq, None, bg, fg, 6, cv2.GC_INIT_WITH_MASK)
    m = np.where((mpeq == cv2.GC_FGD) | (mpeq == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats((m > 127).astype(np.uint8))
    if n > 1:  # fica só a maior mancha (a pessoa)
        maior = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        m = np.where(lab == maior, m, 0).astype(np.uint8)
    m = cv2.GaussianBlur(m, (9, 9), 0)
    rgba = np.dstack([np.array(img), m])
    out = Image.fromarray(rgba, "RGBA")
    return out.crop((x0, y0, x1, y1))


def cartao_rosto(img, rosto_rect=None, raio=46):
    """13/11: o GrabCut não separa o moletom bege da parede bege → cartão de rosto (cabeça + ombros) com cantos
    arredondados; o contorno branco e o brilho vêm de contorno()."""
    w, h = img.size
    fx, fy, fw, fh = rosto_rect or (int(w * 0.36), int(h * 0.31), int(w * 0.31), int(h * 0.5))
    x0, x1 = max(0, int(fx - 0.22 * fw)), min(w, int(fx + 1.22 * fw))
    y0, y1 = max(0, int(fy - 0.55 * fh)), h
    c = img.crop((x0, y0, x1, y1)).convert("RGBA")
    m = Image.new("L", c.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, c.width - 1, c.height + raio], radius=raio, fill=255)
    c.putalpha(m)
    return c


def contorno(rgba, px, cor):
    """Contorno branco grosso + brilho colorido por trás do recorte."""
    m = px * 5
    maior = Image.new("RGBA", (rgba.width + 2 * m, rgba.height + 2 * m), (0, 0, 0, 0))
    maior.paste(rgba, (m, m))
    rgba = maior
    alfa = rgba.split()[-1]
    grande = alfa.filter(ImageFilter.MaxFilter(px * 2 + 1))
    brilho = alfa.filter(ImageFilter.MaxFilter(px * 4 + 1)).filter(ImageFilter.GaussianBlur(px * 2))
    base = Image.new("RGBA", rgba.size, (0, 0, 0, 0))
    base.paste(Image.new("RGBA", rgba.size, cor + (255,)), (0, 0), brilho)
    base.paste(Image.new("RGBA", rgba.size, (255, 255, 255, 255)), (0, 0), grande)
    base.alpha_composite(rgba)
    return base


def texto(d, xy, s, tam, cor, borda=10):
    f = ImageFont.truetype(FONTE, tam)
    d.text(xy, s, font=f, fill=cor, stroke_width=borda, stroke_fill=(12, 0, 24))
    return d.textbbox(xy, s, font=f, stroke_width=borda)


def caber(s, maximo, largura):
    t = maximo
    while t > 40 and ImageFont.truetype(FONTE, t).getlength(s) > largura:
        t -= 4
    return t


def capa(campeao, rosto, linhas, selo=None, jogo=None, destino="capa.jpg", lado_rosto="direita", rosto_rect=None, modo_rosto="cartao"):
    chave = campeao.lower().replace(" ", "").replace("'", "")
    cor = CORES.get(chave, (150, 90, 255))
    # fundo: splash
    sp = SPLASH / f"{campeao.replace(' ', '')}_0.jpg"
    fundo = Image.open(sp).convert("RGB") if sp.exists() else Image.new("RGB", (W, H), (20, 10, 40))
    r = max(W / fundo.width, H / fundo.height)
    fundo = fundo.resize((int(fundo.width * r) + 1, int(fundo.height * r) + 1), Image.LANCZOS)
    fundo = fundo.crop(((fundo.width - W) // 2, 0, (fundo.width - W) // 2 + W, H))
    fundo = ImageEnhance.Color(fundo).enhance(1.25)
    grad = Image.linear_gradient("L").rotate(90).resize((W, H))  # escuro à esquerda
    escuro = Image.new("RGB", (W, H), (10, 0, 25))
    fundo = Image.composite(escuro, fundo, grad.point(lambda v: int(v * 0.78)))
    tela = fundo.convert("RGBA")
    d = ImageDraw.Draw(tela)
    # cartão com o print da jogada
    if jogo:
        q = quadro(*jogo)
        q = q.crop((q.width * 0.18, 0, q.width * 0.82, q.height * 0.86))
        q = ImageEnhance.Contrast(ImageEnhance.Color(q).enhance(1.3)).enhance(1.1).resize((470, 290), Image.LANCZOS)
        cart = Image.new("RGBA", (q.width + 16, q.height + 16), (255, 255, 255, 255))
        cart.paste(q, (8, 8))
        cart = cart.rotate(4, expand=True, resample=Image.BICUBIC)
        tela.alpha_composite(cart, (36, H - cart.height - 18))
        if selo:
            f = ImageFont.truetype(FONTE, 40)
            lw = int(f.getlength(selo)) + 36
            sx, sy = 54, H - 78
            d.rounded_rectangle([sx, sy, sx + lw, sy + 58], radius=14, fill=cor + (255,), outline=(255, 255, 255),
                                width=4)
            d.text((sx + 18, sy + 4), selo, font=f, fill=(255, 255, 255), stroke_width=3, stroke_fill=(12, 0, 24))
    # rosto recortado
    img = quadro(*rosto)
    pessoa = cartao_rosto(img, rosto_rect) if modo_rosto == "cartao" else recortar_pessoa(img, rosto_rect)
    alvo_h = int(H * 0.94)
    larg_max = int(W * 0.46)
    esc = min(alvo_h / pessoa.height, larg_max / pessoa.width)
    pessoa = pessoa.resize((int(pessoa.width * esc), int(pessoa.height * esc)), Image.LANCZOS)
    pessoa = ImageEnhance.Contrast(ImageEnhance.Brightness(pessoa).enhance(1.08)).enhance(1.12)
    pessoa = contorno(pessoa, 7, cor)
    px = W - pessoa.width - 6 if lado_rosto == "direita" else 6
    tela.alpha_composite(pessoa, (px, max(0, H - pessoa.height + 40)))
    # texto gigante (lado oposto ao rosto)
    larg = int(W * 0.50)
    y = 26
    for i, s in enumerate(linhas[:3]):
        t = caber(s, 150 if i == 0 else 120, larg)
        cx = 40
        bb = texto(d, (cx, y), s, t, (255, 216, 64) if i == 0 else (255, 255, 255))
        y = bb[3] - 8
    tela.convert("RGB").save(destino, quality=93)
    return destino


if __name__ == "__main__":
    a = sys.argv[1:]
    print(capa(a[0], (a[1], float(a[2])), a[3].split("|"), destino=a[4] if len(a) > 4 else "capa.jpg"))
