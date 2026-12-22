r"""Capa no padrão "Darius ROTÍSIMO" (referência viral que o Bruno mandou em 06/12, adaptada à regra da skill):
  esquerda  = rosto REAL do Bruno (quadro da CAM, recortado com rembg, contorno branco) na frente da splash do Veigar
  direita   = o lance REAL da partida (quadro da gravação, recortado e com moldura), inclinado
  1 número ou palavra grande + seta vermelha apontando para o lance. Máx. 3 elementos. Selo "VEIGAR ADC".
Uso: .venv\Scripts\python.exe -X utf8 scripts\capa_darius.py <config.json> <saida.jpg>
config = {"cam": "...mp4", "t_cam": s, "jogo": "...mp4", "t_jogo": s, "centro": [x, y], "alvo": [x, y],
          "zoom": 1.0, "texto": ["20", "KILLS"], "cor": "amarelo|vermelho"}   (centro/alvo em px do quadro 1920x1080)"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
DD = RAIZ / "recursos" / "ddragon" / "img"
FONTE = "C:/Windows/Fonts/bahnschrift.ttf"
W, H = 1280, 720
CORES = {"amarelo": (255, 214, 40), "vermelho": (255, 50, 50), "branco": (255, 255, 255)}
VERMELHO = (235, 30, 30)


def fonte(t):
    f = ImageFont.truetype(FONTE, t)
    try:
        f.set_variation_by_name("Bold")
    except Exception:  # noqa: BLE001
        pass
    return f


def quadro(video, t):
    with tempfile.TemporaryDirectory() as d:
        q = Path(d) / "q.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t}", "-i", str(RAIZ / video), "-frames:v", "1",
                        "-vf", "scale=1920:1080", str(q)], check=True)
        return Image.open(q).convert("RGB")


def rosto(cam, t):
    from rembg import new_session, remove
    im = quadro(cam, t)
    im = ImageEnhance.Brightness(im).enhance(1.1)
    im = ImageEnhance.Contrast(im).enhance(1.15)
    im = ImageEnhance.Color(im).enhance(1.15)
    p = remove(im, session=new_session("birefnet-portrait"))
    bb = p.split()[-1].getbbox()
    return p.crop((bb[0], bb[1], bb[2], bb[1] + int((bb[3] - bb[1]) * 0.72)))


def seta(d, a, b, cor=VERMELHO, larg=26):
    (x0, y0), (x1, y1) = a, b
    ang = math.atan2(y1 - y0, x1 - x0)
    ponta = 62
    xb, yb = x1 - ponta * math.cos(ang), y1 - ponta * math.sin(ang)
    for w, c in ((larg + 14, (0, 0, 0)), (larg, cor)):
        d.line((x0, y0, xb, yb), fill=c, width=w)
        esp = 52 + (w - larg)
        pts = [(x1 + (w - larg) * math.cos(ang), y1 + (w - larg) * math.sin(ang)),
               (xb + esp * math.cos(ang + math.pi / 2), yb + esp * math.sin(ang + math.pi / 2)),
               (xb + esp * math.cos(ang - math.pi / 2), yb + esp * math.sin(ang - math.pi / 2))]
        d.polygon(pts, fill=c)


def montar(c):
    # fundo: splash do Veigar escurecida, roxo → vermelho
    sp = Image.open(DD / "splash_Veigar_0.jpg").convert("RGB")
    sp = sp.resize((int(sp.width * 1.25), int(sp.height * 1.25)), Image.LANCZOS).crop((300, 60, 300 + W, 60 + H))
    fundo = ImageEnhance.Brightness(ImageEnhance.Color(sp).enhance(1.3)).enhance(0.55)
    tinta = Image.new("RGB", (W, H), (60, 0, 40))
    fundo = Image.blend(fundo, tinta, 0.25)

    # lance do jogo (direita), recortado no centro pedido e com moldura branca
    j = quadro(c["jogo"], c["t_jogo"])
    j = ImageEnhance.Color(ImageEnhance.Contrast(j).enhance(1.15)).enhance(1.3)
    z = c.get("zoom", 1.0)
    cw, ch = int(1100 / z), int(620 / z)
    cx, cy = c["centro"]
    x0 = min(max(0, cx - cw // 2), 1920 - cw)
    y0 = min(max(0, cy - ch // 2), 1080 - ch)
    j = j.crop((x0, y0, x0 + cw, y0 + ch)).resize((860, 484), Image.LANCZOS)
    ax, ay = (c["alvo"][0] - x0) * 860 / cw, (c["alvo"][1] - y0) * 484 / ch
    mold = Image.new("RGBA", (860 + 20, 484 + 20), (255, 255, 255, 255))
    mold.paste(j, (10, 10))
    rot = mold.rotate(3, expand=True, resample=Image.BICUBIC)
    px, py = W - rot.width - 10, 18
    sombra = Image.new("RGBA", rot.size, (0, 0, 0, 0))
    sombra.paste((0, 0, 0, 170), (0, 0), rot.split()[-1])
    fundo.paste(sombra.filter(ImageFilter.GaussianBlur(10)), (px + 10, py + 14), sombra.filter(ImageFilter.GaussianBlur(10)))
    fundo.paste(rot, (px, py), rot)
    # posição do alvo depois da rotação (3° anti-horário em torno do centro)
    ox, oy = ax + 10 - mold.width / 2, ay + 10 - mold.height / 2
    r = math.radians(3)
    alvo = (px + rot.width / 2 + ox * math.cos(r) + oy * math.sin(r), py + rot.height / 2 - ox * math.sin(r) + oy * math.cos(r))

    # rosto (esquerda), contorno branco grosso
    if c.get("splash"):   # sem CAM boa (ex.: partida só no VOD): campeão da splash oficial no lugar do rosto (ref. Darius)
        from rembg import new_session, remove
        sp2 = Image.open(DD / c["splash"]).convert("RGB")
        if c.get("recorte"):
            sp2 = sp2.crop(tuple(c["recorte"]))
        p = sp2.convert("RGBA")        # foto inteira (o recorte automático da splash falhou na Soraka, 07/12)
    else:
        p = rosto(c["cam"], c["t_cam"])
    esc = 600 / p.height
    p = p.resize((int(p.width * esc), 600), Image.LANCZOS)
    a = p.split()[-1]
    topo = None
    if a.crop((0, 0, a.width, 3)).getextrema()[1] > 0:   # cabeça encostada no topo da CAM: some em degradê, sem borda reta
        grad = Image.linear_gradient("L").resize((a.width, 70))
        topo = Image.new("L", a.size, 255)
        topo.paste(grad, (0, 0))
        from PIL import ImageChops
        a = ImageChops.multiply(a, topo)
        p.putalpha(a)
    borda = a.filter(ImageFilter.MaxFilter(19)).filter(ImageFilter.GaussianBlur(2))
    if topo is not None:
        from PIL import ImageChops
        g = Image.linear_gradient("L").resize((a.width, 140))
        t2 = Image.new("L", a.size, 255)
        t2.paste(g, (0, 0))
        borda = ImageChops.multiply(borda, t2)
    fx = max(-60, 210 - p.width // 2)
    fy = H - p.height + 40
    fundo.paste((255, 255, 255), (fx, fy), borda)
    fundo.paste(p, (fx, fy), a)

    # número/palavra grande embaixo à direita + seta vermelha para o lance
    d = ImageDraw.Draw(fundo)
    cor = CORES[c.get("cor", "amarelo")]
    linhas = [" ".join(c["texto"])]
    tam = 150
    f = fonte(tam)
    larg = max(d.textlength(ln, font=f) for ln in linhas)
    while larg > 780:
        tam -= 6
        f = fonte(tam)
        larg = max(d.textlength(ln, font=f) for ln in linhas)
    y = H - 22 - int(tam * 0.95) * len(linhas)
    tx = W - 40 - larg
    topo_texto = (tx + larg * 0.5, y + 8)
    seta(d, topo_texto, (alvo[0], alvo[1] + 30))
    for i, ln in enumerate(linhas):
        wl = d.textlength(ln, font=f)
        x = W - 40 - wl
        d.text((x + 7, y + 9), ln, font=f, fill=(0, 0, 0), stroke_width=14, stroke_fill=(0, 0, 0))
        d.text((x, y), ln, font=f, fill=cor, stroke_width=12, stroke_fill=(10, 0, 10))
        y += int(tam * 0.95)

    # selo de série
    fs = fonte(30)
    ws = d.textlength("VEIGAR ADC", font=fs)
    d.rounded_rectangle((24, 22, 24 + ws + 34, 72), 12, fill=(150, 70, 255), outline=(255, 255, 255), width=3)
    d.text((41, 30), "VEIGAR ADC", font=fs, fill=(255, 255, 255))
    return fundo


if __name__ == "__main__":
    cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    montar(cfg).save(sys.argv[2], quality=93)
    print(sys.argv[2])
