r"""Capa no padrão BR (Bot Lane / Kamikat), pedido do Bruno 07/12: SUTIL, 3 peças.
  fundo  = splash oficial do campeão do vídeo (esquerda, viva)
  rosto  = foto POSADA do banco (trabalho/banco_rostos), recortada uma vez e reutilizada (direita, grande)
  texto  = 1 palavra/frase curta de opinião, embaixo à esquerda (+ linha pequena opcional em cima)
Uso: .venv\Scripts\python.exe -X utf8 scripts\capa_banco.py <config.json> <saida.jpg>
config = {"foto": "20261031_144411", "splash": "splash_Soraka_0.jpg", "foco_splash": 0.3,
          "texto": "CURA ISSO", "linha": "matei 7 vezes", "cor": "branco|amarelo|vermelho", "espelhar": false}"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

RAIZ = Path(__file__).resolve().parents[1]
BANCO = RAIZ / "trabalho" / "banco_rostos"
DD = RAIZ / "recursos" / "ddragon" / "img"
FONTE = "C:/Windows/Fonts/bahnschrift.ttf"
W, H = 1280, 720
CORES = {"branco": (255, 255, 255), "amarelo": (255, 214, 40), "vermelho": (255, 60, 60)}


def fonte(t):
    f = ImageFont.truetype(FONTE, t)
    try:
        f.set_variation_by_name("Bold")
    except Exception:  # noqa: BLE001
        pass
    return f


def recorte(nome):
    """Recorta a foto do banco uma vez (cache em banco_rostos/recorte/)."""
    out = BANCO / "recorte" / f"{nome}.png"
    if out.exists():
        return Image.open(out)
    from rembg import new_session, remove
    im = ImageOps.exif_transpose(Image.open(BANCO / "jpg" / f"{nome}.jpg")).convert("RGB")
    im.thumbnail((1600, 1600))
    p = remove(im, session=new_session("birefnet-portrait"))
    p = p.crop(p.split()[-1].getbbox())
    out.parent.mkdir(exist_ok=True)
    p.save(out)
    return p


def montar(c):
    # fundo: splash do campeão, cobrindo tudo, foco horizontal ajustável
    sp = Image.open(DD / c["splash"]).convert("RGB")
    if c.get("espelhar_splash"):          # campeão do lado direito da splash ficaria atrás do rosto
        sp = ImageOps.mirror(sp)
    esc = H / sp.height * c.get("zoom_splash", 1.08)
    sp = sp.resize((int(sp.width * esc), int(sp.height * esc)), Image.LANCZOS)
    fx = int((sp.width - W) * c.get("foco_splash", 0.3))
    fundo = sp.crop((fx, 0, fx + W, H))
    fundo = ImageEnhance.Color(ImageEnhance.Contrast(fundo).enhance(1.1)).enhance(1.2)
    # escurece o lado direito (atrás do rosto) e embaixo (atrás do texto), suave
    grad = Image.linear_gradient("L").rotate(90).resize((W, H))          # 0 à esquerda -> 255 à direita
    escuro = Image.new("RGB", (W, H), (8, 4, 20))
    v2 = c.get("layout") == "v2"   # 09/12: padrão das capas do Kami que o Bruno mandou (arte viva, rosto só cabeça+ombro)
    if v2:
        fundo = ImageEnhance.Brightness(ImageEnhance.Color(fundo).enhance(1.25)).enhance(1.12)
    fundo = Image.composite(escuro, fundo, grad.point(lambda v: int(v * (0.22 if v2 else 0.55))))
    base = Image.linear_gradient("L").resize((W, H))                     # 0 em cima -> 255 embaixo
    fundo = Image.composite(escuro, fundo, base.point(lambda v: max(0, int((v - (175 if v2 else 120)) * (2.2 if v2 else 1.4)))))

    # rosto: grande, à direita, cortado no peito (sai pela borda de baixo)
    import numpy as np
    import cv2
    p = recorte(c["foto"])
    if c.get("espelhar"):
        p = ImageOps.mirror(p)
    # enquadramento igual em todas (07/12 "não estão bem acertadas"): mede a cabeça pelo recorte
    al = np.array(p.split()[-1]) > 128
    lin = np.where(al.any(1))[0]
    topo_c = lin[0]
    faixa = al[topo_c: topo_c + int(p.height * 0.28)]
    larg = [r.sum() for r in faixa if r.any()]
    cab = np.percentile(larg, 85)
    cols = np.where(faixa.any(0))[0]
    cx_cab = (cols[0] + cols[-1]) / 2
    esc = c.get("cabeca_px", 320) / cab
    p = p.resize((int(p.width * esc), int(p.height * esc)), Image.LANCZOS)
    px = int(c.get("cabeca_x", 985) - cx_cab * esc)
    py = int(c.get("cabeca_topo", 40) - topo_c * esc)

    # tom puxado para o da splash (transferência de cor em LAB, parcial) + luz de contorno da cor da splash
    ref = np.array(fundo.crop((0, 0, int(W * 0.55), H)).convert("RGB"))
    ref_lab = cv2.cvtColor(ref, cv2.COLOR_RGB2LAB).astype(np.float32)
    rgb = np.array(p.convert("RGB"))
    msk = np.array(p.split()[-1]) > 128
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    forca = c.get("tom", 0.35)
    for ch, k in ((0, forca * 0.5), (1, forca), (2, forca)):
        m_s, s_s = lab[..., ch][msk].mean(), lab[..., ch][msk].std() + 1e-3
        m_r, s_r = ref_lab[..., ch].mean(), ref_lab[..., ch].std() + 1e-3
        novo = (lab[..., ch] - m_s) * (1 + (s_r / s_s - 1) * k * 0.5) + m_s + (m_r - m_s) * k
        lab[..., ch] = novo
    rgb2 = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
    # camiseta branca não rouba a cena: escurece de leve de cima p/ baixo do peito
    yy = np.linspace(0, 1, rgb2.shape[0])[:, None, None]
    sombra_y = np.clip((yy - 0.55) / 0.45, 0, 1) * 0.45
    rgb2 = (rgb2 * (1 - sombra_y)).astype(np.uint8)
    # luz de contorno (rim) com a cor mais viva da splash
    hsv = cv2.cvtColor(ref, cv2.COLOR_RGB2HSV).reshape(-1, 3)
    viva = ref.reshape(-1, 3)[np.argsort(hsv[:, 1].astype(int) * hsv[:, 2].astype(int))[-2000:]].mean(0)
    a_np = np.array(p.split()[-1]).astype(np.float32) / 255
    rim = np.clip(a_np - cv2.erode(a_np, np.ones((15, 15), np.uint8)), 0, 1)
    rim = cv2.GaussianBlur(rim, (0, 0), 6)[..., None] * c.get("rim", 0.55)
    rgb2 = np.clip(rgb2 + rim * (viva - rgb2 * 0.3), 0, 255).astype(np.uint8)
    if v2:   # só cabeça e começo dos ombros: o corpo (camiseta) não cobre a capa
        y_cab = topo_c * esc
        ini, fim = y_cab + cab * esc * c.get("corte_ini", 1.45), y_cab + cab * esc * c.get("corte_fim", 1.95)
        yy2 = np.arange(a_np.shape[0])[:, None]
        a_np = a_np * np.clip((fim - yy2) / max(fim - ini, 1), 0, 1)
    p = Image.fromarray(rgb2).convert("RGBA")
    p.putalpha(Image.fromarray((a_np * 255).astype(np.uint8)))
    a = p.split()[-1]
    # contorno branco fino + sombra (padrão dos canais BR)
    borda = a.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(1.5))
    sombra = a.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.7))
    fundo.paste((0, 0, 0), (px - 14, py + 6), sombra)
    fundo.paste((255, 255, 255), (px, py), borda)
    fundo.paste(p, (px, py), a)

    # texto: embaixo à esquerda
    d = ImageDraw.Draw(fundo)
    cor = CORES[c.get("cor", "branco")]
    txt = c["texto"]
    lim = c.get("larg_max", 1180 if v2 else 720)
    tam = 150 if v2 else 170
    f = fonte(tam)
    while d.textlength(txt, font=f) > lim:
        tam -= 4
        f = fonte(tam)
    y = H - 30 - int(tam * 0.92)
    x = 44
    if c.get("linha") and not v2:
        fl = fonte(max(40, int(tam * 0.36)))
        topo = d.textbbox((x, y), txt, font=f, stroke_width=12)[1]
        alt_l = d.textbbox((0, 0), c["linha"], font=fl, stroke_width=7)
        yl = topo - (alt_l[3] - alt_l[1]) - 10 - alt_l[1]
        d.text((x + 4, yl + 4), c["linha"], font=fl, fill=(0, 0, 0), stroke_width=8, stroke_fill=(0, 0, 0))
        d.text((x, yl), c["linha"], font=fl, fill=(255, 214, 40), stroke_width=7, stroke_fill=(0, 0, 0))
    if c.get("tag"):   # 14/12 (B10b): quem fala a frase (ex.: "RITA"), plaquinha no estilo da do vídeo
        ft = fonte(54); tg = c["tag"]; topo = d.textbbox((x, y), txt, font=f, stroke_width=12)[1]
        wt = d.textlength(tg, font=ft); y0 = topo - 92
        d.rounded_rectangle((x, y0, x + wt + 86, y0 + 78), 18, fill=(14, 12, 22), outline=(255, 196, 60), width=5)
        d.ellipse((x + 22, y0 + 27, x + 46, y0 + 51), fill=(255, 196, 60))
        d.text((x + 62, y0 + 8), tg, font=ft, fill=(255, 255, 255))
    d.text((x + 6, y + 8), txt, font=f, fill=(0, 0, 0), stroke_width=14, stroke_fill=(0, 0, 0))
    d.text((x, y), txt, font=f, fill=cor, stroke_width=12, stroke_fill=(0, 0, 0))

    if v2 and c.get("sem_moldura"):   # 14/12: sem borda e sem selo (um foco só, B10b)
        return fundo
    if v2:
        cor_b = tuple(c.get("cor_borda", (170, 90, 255)))
        brilho = Image.new("L", (W, H), 0); db = ImageDraw.Draw(brilho)
        db.rectangle((14, 14, W - 15, H - 15), outline=255, width=4)
        glow = brilho.filter(ImageFilter.GaussianBlur(6))
        fundo.paste(cor_b, (0, 0), glow); fundo.paste(cor_b, (0, 0), brilho)
        d = ImageDraw.Draw(fundo)
        fs = fonte(24); selo = c.get("selo", "VEIGAR"); ws = d.textlength(selo, font=fs)
        d.rectangle((14, 14, 14 + ws + 30, 50), fill=(10, 10, 18))
        d.text((29, 18), selo, font=fs, fill=(255, 255, 255))
        return fundo
    # selo pequeno de série
    fs = fonte(26)
    selo = c.get("selo", "VEIGAR ADC"); ws = d.textlength(selo, font=fs)
    d.rounded_rectangle((24, 22, 24 + ws + 28, 64), 10, fill=(150, 70, 255), outline=(255, 255, 255), width=2)
    d.text((38, 29), selo, font=fs, fill=(255, 255, 255))
    return fundo


if __name__ == "__main__":
    cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    montar(cfg).save(sys.argv[2], quality=93)
    print(sys.argv[2])
