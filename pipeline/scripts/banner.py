"""Monta o banner do canal (2560x1440) a partir da arte do Gemini, sem precisar de nova imagem.

Uso: .venv\\Scripts\\python.exe scripts\\banner.py
Faixa central nítida (zona segura do telemóvel, 1546x423) com o personagem e o autocarro; à volta, a mesma
arte ampliada, desfocada e escurecida (só aparece no computador/TV). Texto "LINHA 095" à esquerda.
Saída: recursos\\marca\\banner_final.jpg (+ prévia do telemóvel em banner_telemovel.jpg).
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

PASTA = Path(__file__).resolve().parent.parent
MARCA = PASTA / "recursos" / "marca"
FONTE = r"C:\Windows\Fonts\impact.ttf"
W, H = 2560, 1440
SW, SH = 1546, 423
RECORTE = (40, 132, 1010, 398)  # na arte_v1 (1024x572): do topo do chapéu ao queixo, personagem + autocarro


def main():
    arte = Image.open(MARCA / "arte_v1.webp").convert("RGB")
    # fundo: a arte a cobrir tudo, desfocada e escura
    fundo = arte.resize((W, int(W * arte.height / arte.width)), Image.LANCZOS)
    fundo = fundo.crop((0, (fundo.height - H) // 2, W, (fundo.height - H) // 2 + H))
    fundo = fundo.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.55))

    # faixa nítida, com as pontas a desvanecer para o fundo
    rw, rh = RECORTE[2] - RECORTE[0], RECORTE[3] - RECORTE[1]
    faixa = arte.crop(RECORTE).resize((round(rw * SH / rh), SH), Image.LANCZOS)  # sem esticar a cara
    mascara = Image.new("L", faixa.size, 255)
    d = ImageDraw.Draw(mascara)
    for i in range(70):
        a = int(255 * i / 70)
        d.line([(i, 0), (i, SH)], fill=a)
        d.line([(faixa.width - 1 - i, 0), (faixa.width - 1 - i, SH)], fill=a)
    x0, y0 = (W - faixa.width) // 2, (H - SH) // 2
    fundo.paste(faixa, (x0, y0), mascara)

    # texto à esquerda, dentro da zona segura, com fundo escuro suave para se ler
    sx0 = (W - SW) // 2
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle([sx0 + 20, y0 + 70, sx0 + 610, y0 + SH - 70], 30, fill=(20, 5, 40, 170))
    fundo = Image.alpha_composite(fundo.convert("RGBA"), sombra.filter(ImageFilter.GaussianBlur(6))).convert("RGB")
    d = ImageDraw.Draw(fundo)
    f1, f2 = ImageFont.truetype(FONTE, 96), ImageFont.truetype(FONTE, 44)
    d.text((sx0 + 55, y0 + 92), "LINHA 095", font=f1, fill=(255, 176, 0), stroke_width=4, stroke_fill=(40, 10, 0))
    d.text((sx0 + 58, y0 + 205), "BRUNTOSTA", font=f2, fill="white", stroke_width=3, stroke_fill="black")
    d.text((sx0 + 58, y0 + 258), "VEIGAR · LOL · EUW", font=f2, fill=(205, 170, 255), stroke_width=3, stroke_fill="black")

    fundo.save(MARCA / "banner_final.jpg", quality=92)
    fundo.crop((sx0, y0, sx0 + SW, y0 + SH)).save(MARCA / "banner_telemovel.jpg", quality=90)
    print(MARCA / "banner_final.jpg")


if __name__ == "__main__":
    main()
