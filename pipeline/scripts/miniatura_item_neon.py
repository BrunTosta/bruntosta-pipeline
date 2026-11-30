"""Miniatura "item neon" (F4, 14/11) — inspirada na GRAMÁTICA das miniaturas do Martinys (splash do campeão + itens em quadros neon com rótulo +
título gigante em gradiente com contorno), com identidade BrunTosta (paleta Veigar) e DADOS REAIS no lugar do ∞: KDA e ouro vêm da Riot.
Só gera 1280x720 em saida\\amostras_f4\\miniaturas\\; NÃO publica nada, NÃO altera capas existentes (thumbnail_gen/capa_v3/capa_kit ficam como estão).
Splash e ícones: oficiais da Riot (Data Dragon, já usados pelo pipeline) = risco de direitos verde. Sem rosto (opção futura).
Uso: .venv\\Scripts\\python.exe scripts\\miniatura_item_neon.py [kda|ouro]
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
PASTA = Path(__file__).resolve().parent.parent
SAIDA = PASTA / "saida" / "amostras_f4" / "miniaturas"
FONTE = PASTA / "assets" / "fonts" / "Anton-Regular.ttf"
PROJ = PASTA / "trabalho" / "2026-11-10_23-42-43"
ITENS = ["3089", "4645", "3135"]            # Capuz da Morte de Rabadon, Chama Sombria, Cajado do Vazio (itens finais da partida 1)
CORES = [(164, 92, 255), (255, 122, 46), (40, 220, 255)]   # roxo, laranja, ciano: código de cor por item
L, A = 1280, 720


def fonte(n):
    return ImageFont.truetype(str(FONTE), n)


def kfmt(v):
    return f"{'+' if v >= 0 else '-'}{abs(v) / 1000:.1f}K".replace(".", ",")


def brilho(camada, raio, vezes=2):
    g = camada.filter(ImageFilter.GaussianBlur(raio))
    for _ in range(vezes - 1):
        g = Image.alpha_composite(g, camada.filter(ImageFilter.GaussianBlur(raio)))
    return g


def fundo(splash, cor):
    base = splash.convert("RGB")
    s = max(L / base.width, A / base.height) * 1.25
    bg = base.resize((int(base.width * s), int(base.height * s)), Image.LANCZOS)
    bg = bg.crop(((bg.width - L) // 2, (bg.height - A) // 2, (bg.width - L) // 2 + L, (bg.height - A) // 2 + A)).filter(ImageFilter.GaussianBlur(9))
    bg = Image.blend(bg, Image.new("RGB", (L, A), (14, 4, 36)), 0.62)                     # escurece e puxa para o roxo do Veigar
    grad = Image.new("RGB", (L, A))
    d = ImageDraw.Draw(grad)
    for y in range(A):
        t = y / A
        d.line([(0, y), (L, y)], fill=(int(cor[0] * (1 - t) * 0.5 + 8), int(cor[1] * (1 - t) * 0.5 + 4), int(cor[2] * (1 - t) * 0.5 + 24)))
    bg = ImageChops.screen(bg, grad.point(lambda v: int(v * 0.55)))
    return bg.convert("RGBA")


def campeao(splash):
    im = splash.convert("RGBA")
    s = (A * 1.08) / im.height
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    mask = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(mask)
    d.ellipse([im.width * 0.12, im.height * 0.02, im.width * 0.88, im.height * 1.02], fill=255)   # recorte oval com borda suave
    im.putalpha(mask.filter(ImageFilter.GaussianBlur(60)))
    return im


def quadro_item(tela, icone, xy, lado, cor, rotulo):
    x, y = xy
    neon = Image.new("RGBA", (L, A), (0, 0, 0, 0))
    ImageDraw.Draw(neon).rectangle([x - 6, y - 6, x + lado + 6, y + lado + 6], outline=cor + (255,), width=12)
    tela.alpha_composite(brilho(neon, 22, 3))
    tela.alpha_composite(brilho(neon, 8, 1))
    ic = icone.convert("RGBA").resize((lado, lado), Image.LANCZOS)
    tela.alpha_composite(ic, (x, y))
    borda = Image.new("RGBA", (L, A), (0, 0, 0, 0))
    ImageDraw.Draw(borda).rectangle([x - 6, y - 6, x + lado + 6, y + lado + 6], outline=cor + (255,), width=10)
    tela.alpha_composite(borda)
    texto_grad(tela, (x + lado // 2, y + lado + 14), rotulo, 40, (255, 255, 255), cor, stroke=8, centro=True, glow=cor)


def texto_grad(tela, xy, s, tam, topo, base, stroke=14, centro=False, glow=None):
    f = fonte(tam)
    m = Image.new("L", (L, A), 0)
    d = ImageDraw.Draw(m)
    anchor = "ma" if centro else "la"
    d.text(xy, s, font=f, fill=255, anchor=anchor)
    traco = Image.new("L", (L, A), 0)
    ImageDraw.Draw(traco).text(xy, s, font=f, fill=255, anchor=anchor, stroke_width=stroke)
    box = traco.getbbox()
    if glow:
        cam = Image.new("RGBA", (L, A), glow + (0,))
        cam.putalpha(traco.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.9)))
        tela.alpha_composite(cam)
    tela.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (L, A), (7, 2, 15)).split(), traco)))
    if not box:
        return
    g = Image.new("RGB", (L, A))
    gd = ImageDraw.Draw(g)
    for y in range(box[1], box[3]):
        t = (y - box[1]) / max(1, box[3] - box[1])
        gd.line([(0, y), (L, y)], fill=tuple(int(topo[i] * (1 - t) + base[i] * t) for i in range(3)))
    tela.alpha_composite(Image.merge("RGBA", (*g.split(), m)))


def dados():
    riot = json.loads((PROJ / "riot_j1.json").read_text(encoding="utf-8"))
    extra = json.loads((PROJ / "riot_extra_j1.json").read_text(encoding="utf-8"))
    return riot, extra


def gerar(variante):
    import kit_hf
    riot, extra = dados()
    _, _, icone_item = kit_hf._ddragon()
    et = json.loads((PASTA / "config" / "etiquetas_itens.json").read_text(encoding="utf-8"))["itens"]
    splash = Image.open(PASTA / "assets" / "lol" / "splash" / f"{riot['campeao']}_0.jpg")
    cor_tema = (138, 77, 255) if variante == "kda" else (255, 140, 60)
    tela = fundo(splash, cor_tema)
    ch = campeao(splash)
    tela.alpha_composite(ch, ((L - ch.width) // 2, (A - ch.height) // 2 - 30))
    vinheta = Image.new("RGBA", (L, A), (0, 0, 0, 0))
    ImageDraw.Draw(vinheta).rectangle([0, int(A * 0.55), L, A], fill=(5, 1, 14, 150))
    tela.alpha_composite(vinheta.filter(ImageFilter.GaussianBlur(70)))
    pos = [(40, 40), (1020, 40), (40, 340)]   # A e C à esquerda, B à direita: o centro (texto) fica livre
    for iid, xy, cor in zip(ITENS, pos, CORES):
        quadro_item(tela, Image.open(icone_item(iid)), xy, 220, cor, et[iid]["etiqueta"])
    if variante == "kda":
        linha1, linha2, topo, base, brilhoc = riot["campeao"].upper(), riot["kda"], (255, 255, 255), (150, 90, 255), (138, 77, 255)
    else:
        final = extra["final"]["diff"]
        linha1, linha2, topo, base, brilhoc = "OURO DO TIME", kfmt(final), (255, 255, 255), (50, 235, 205), (40, 220, 200)
    texto_grad(tela, (L // 2, 396), linha1, 70, (255, 255, 255), (230, 220, 255), stroke=10, centro=True)
    texto_grad(tela, (L // 2, 470), linha2, 200, topo, base, stroke=16, centro=True, glow=brilhoc)
    SAIDA.mkdir(parents=True, exist_ok=True)
    destino = SAIDA / f"miniatura_item_neon_{variante}.jpg"
    tela.convert("RGB").save(destino, quality=93)
    return destino, (linha1, linha2)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    riot, extra = dados()
    for v in [a for a in sys.argv[1:] if a in ("kda", "ouro")] or ["kda", "ouro"]:
        arq, textos = gerar(v)
        im = Image.open(arq)
        assert im.size == (L, A)
        # o texto da miniatura tem de ser exatamente o dado da Riot (sem erro de digitação, sem número inventado)
        esperado = riot["kda"] if v == "kda" else kfmt(extra["final"]["diff"])
        assert textos[1] == esperado, (textos, esperado)
        print(f"{arq.name}: {textos[0]} / {textos[1]} (dado real conferido)")
