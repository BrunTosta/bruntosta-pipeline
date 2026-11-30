"""Arte da build (runas + itens) com os dados REAIS da partida, para capa, post ou imagem no vídeo.

Uso: .venv\\Scripts\\python.exe scripts\\arte_build.py <projeto> ["TÍTULO"]
Lê trabalho\\<projeto>\\riot.json (riot.py) e grava imagens\\<projeto>\\arte_build.png (1920x1080).
Ícones, nomes PT-BR e splash do Data Dragon da Riot (cache em recursos\\ddragon\\, igual ao build_card.py).
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from build_card import CACHE, DD, FONTE, FONTE_TXT, baixar, dados, icone

PASTA = Path(__file__).resolve().parent.parent
W, H = 1920, 1080
OURO = (255, 205, 70)
AZUL = (110, 200, 255)
ROXO = (150, 90, 255)
CINZA = (190, 185, 210)
NOMES_ARVORE = {8200: "FEITIÇARIA", 8300: "INSPIRAÇÃO", 8100: "DOMINAÇÃO", 8000: "PRECISÃO", 8400: "DETERMINAÇÃO"}
FRAGMENTOS = {  # id → (nome, ícone(s) no Data Dragon; o primeiro que existir)
    5008: ("Força Adaptativa", ["StatModsAdaptiveForceIcon.png"]),
    5005: ("Velocidade de Ataque", ["StatModsAttackSpeedIcon.png"]),
    5007: ("Aceleração de Habilidade", ["StatModsCDRScalingIcon.png"]),
    5010: ("Velocidade de Movimento", ["StatModsMovementSpeedIcon.png"]),
    5001: ("Vida Escalável", ["StatModsHealthPlusIcon.png", "StatModsHealthScalingIcon.png"]),
    5011: ("Vida", ["StatModsHealthScalingIcon.png"]),
    5013: ("Tenacidade", ["StatModsTenacityIcon.png"]),
}
TRANSFORMA = {3040: 3003, 3042: 3004, 3121: 3119}  # item que nasce de outro (Seraph ← Arcanjo...), sem compra própria


def mmss(t):
    return f"{int(t) // 60}:{int(t) % 60:02d}"


def fonte(tam, titulo=False):
    return ImageFont.truetype(FONTE if titulo else FONTE_TXT, tam)


def caixa(base, xy, raio=26):
    """Painel de vidro escuro com borda roxa."""
    camada = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    d.rounded_rectangle(xy, raio, fill=(10, 8, 26, 205), outline=(*ROXO, 255), width=3)
    base.alpha_composite(camada)


def colar(base, img, xy, brilho=None):
    if brilho:  # halo colorido atrás do ícone
        g = Image.new("RGBA", base.size, (0, 0, 0, 0))
        r = img.width // 2 + 14
        cx, cy = xy[0] + img.width // 2, xy[1] + img.height // 2
        ImageDraw.Draw(g).ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*brilho, 150))
        base.alpha_composite(g.filter(ImageFilter.GaussianBlur(16)))
    base.alpha_composite(img, xy)


def item_quadro(img, lado):
    q = Image.new("RGBA", (lado + 6, lado + 6), (*OURO, 255))
    q.alpha_composite(img.resize((lado, lado), Image.LANCZOS), (3, 3))
    return q


def arte(projeto, titulo=None):
    riot = json.loads((PASTA / "trabalho" / projeto / "riot.json").read_text(encoding="utf-8"))
    versao, itens, arvores, feiticos = dados()
    runas = {r["id"]: r for a in arvores for s in a["slots"] for r in s["runes"]}
    runas.update({a["id"]: a for a in arvores})
    feit = {int(f["key"]): f for f in feiticos.values()}
    campeao = riot["campeao"]

    # fundo: splash oficial escurecida + vinheta roxa
    splash = Image.open(baixar(f"{DD}/cdn/img/champion/splash/{campeao}_0.jpg", CACHE / "img" / f"splash_{campeao}_0.jpg"))
    esc = max(W / splash.width, H / splash.height)
    splash = splash.convert("RGBA").resize((int(splash.width * esc), int(splash.height * esc)), Image.LANCZOS)
    base = splash.crop(((splash.width - W) // 2, 0, (splash.width - W) // 2 + W, H))
    base.alpha_composite(Image.new("RGBA", (W, H), (20, 6, 40, 120)))
    vinheta = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vinheta).ellipse([W * 0.28, -H * 0.1, W * 0.72, H * 1.1], fill=255)
    vinheta = vinheta.filter(ImageFilter.GaussianBlur(160))
    escuro = Image.new("RGBA", (W, H), (8, 4, 18, 235))
    escuro.putalpha(Image.eval(vinheta, lambda v: 235 - v * 235 // 255))
    base.alpha_composite(escuro)
    d = ImageDraw.Draw(base)

    # título
    k = riot["kda"]
    kda = f"{k['kills']}/{k['mortes']}/{k['assists']}" if isinstance(k, dict) else str(k)
    titulo = titulo or f"{campeao.upper()} ADC: A BUILD DO {kda}"
    parte1, _, parte2 = titulo.partition(":")
    ft = fonte(96, True)
    w1 = d.textlength(parte1 + ":", font=ft) if parte2 else 0
    w2 = d.textlength(parte2, font=ft)
    x = (W - w1 - w2) // 2
    if parte2:
        d.text((x, 28), parte1 + ":", font=ft, fill=AZUL, stroke_width=5, stroke_fill="black")
    d.text((x + w1, 28), parte2 if parte2 else parte1, font=ft, fill="white", stroke_width=5, stroke_fill="black")

    # ---------- RUNAS (esquerda) ----------
    L = (40, 160, 700, 1040)
    caixa(base, L)
    d.text(((L[0] + L[2]) // 2, L[1] + 18), "RUNAS", font=fonte(78, True), fill=OURO, anchor="mt",
           stroke_width=3, stroke_fill="black")
    r = riot["runas"]
    escolhas = r["escolhas"]
    y = L[1] + 115
    arv = runas[r["primaria"]]
    colar(base, icone(f"{DD}/cdn/img/{arv['icon']}", f"arvore_{r['primaria']}.png", 44), (L[0] + 30, y))
    d.text((L[0] + 86, y + 22), NOMES_ARVORE.get(r["primaria"], ""), font=fonte(30), fill=AZUL, anchor="lm")
    y += 62
    chave = runas[escolhas[0]]
    colar(base, icone(f"{DD}/cdn/img/{chave['icon']}", f"runa_{escolhas[0]}.png", 116), (L[0] + 30, y), brilho=ROXO)
    d.text((L[0] + 172, y + 58), chave["name"].upper(), font=fonte(52, True), fill="white", anchor="lm",
           stroke_width=3, stroke_fill="black")
    y += 128
    for rid in escolhas[1:4]:
        ru = runas[rid]
        colar(base, icone(f"{DD}/cdn/img/{ru['icon']}", f"runa_{rid}.png", 56), (L[0] + 50, y))
        d.text((L[0] + 130, y + 28), ru["name"], font=fonte(32), fill="white", anchor="lm")
        y += 64
    y += 12
    d.line([L[0] + 30, y, L[2] - 30, y], fill=(*ROXO, 255), width=2)
    y += 18
    arv2 = runas[r["secundaria"]]
    colar(base, icone(f"{DD}/cdn/img/{arv2['icon']}", f"arvore_{r['secundaria']}.png", 44), (L[0] + 30, y))
    d.text((L[0] + 86, y + 22), NOMES_ARVORE.get(r["secundaria"], ""), font=fonte(30), fill=AZUL, anchor="lm")
    y += 62
    for rid in escolhas[4:6]:
        ru = runas[rid]
        colar(base, icone(f"{DD}/cdn/img/{ru['icon']}", f"runa_{rid}.png", 56), (L[0] + 50, y))
        d.text((L[0] + 130, y + 28), ru["name"], font=fonte(32), fill="white", anchor="lm")
        y += 64
    # fragmentos + feitiços na mesma linha de baixo
    y = L[3] - 118
    passo = (L[2] - L[0] - 40) // 5
    blocos = []
    for fid in r.get("fragmentos", []):
        nome, ficheiros = FRAGMENTOS.get(fid, ("?", []))
        img = None
        for f in ficheiros:
            try:
                img = Image.open(baixar(f"{DD}/cdn/img/perk-images/StatMods/{f}", CACHE / "img" / f)).convert("RGBA")
                break
            except Exception:
                continue
        blocos.append((img, nome.replace(" ", "\n", 1), False))
    for sid in riot.get("feiticos", []):
        fe = feit.get(sid)
        if fe:
            blocos.append((icone(f"{DD}/cdn/{versao}/img/spell/{fe['image']['full']}", fe["image"]["full"], 52),
                           fe["name"], True))
    for i, (img, nome, quadrado) in enumerate(blocos):
        cx = L[0] + 20 + passo * i + passo // 2
        if img is not None:
            lado = 52 if quadrado else 46
            img = img.resize((lado, lado), Image.LANCZOS)
            if not quadrado:  # fragmentos são pequenos: disco escuro por trás
                ImageDraw.Draw(base).ellipse([cx - 30, y - 4, cx + 30, y + 56], fill=(30, 24, 50, 255),
                                             outline=(*CINZA, 255), width=2)
            colar(base, img, (cx - lado // 2, y + 26 - lado // 2))
        d.multiline_text((cx, y + 68), nome, font=fonte(19), fill=CINZA, anchor="ma", align="center", spacing=2)
    d.text((L[0] + 30, y - 30), "FRAGMENTOS", font=fonte(20), fill=AZUL)
    d.text((L[0] + 20 + passo * 3 + 10, y - 30), "FEITIÇOS", font=fonte(20), fill=AZUL)

    # ---------- ITENS (direita) ----------
    R = (1220, 160, 1880, 1040)
    caixa(base, R)
    d.text(((R[0] + R[2]) // 2, R[1] + 18), "ITENS", font=fonte(78, True), fill=OURO, anchor="mt",
           stroke_width=3, stroke_fill="black")
    compras = [c for c in riot["compras"] if c["tipo"] == "ITEM_PURCHASED"]
    hora = {}
    for c in compras:
        hora[c["item"]] = c["t"]  # última compra de cada item
    finais = [i for i in riot["itens_finais"] if i and str(i) in itens and "Trinket" not in itens[str(i)]["tags"]]
    botas = [i for i in hora if "Boots" in itens.get(str(i), {}).get("tags", []) and i not in (1001, 2422)]
    bota = next((i for i in finais if i in botas), botas[-1] if botas else None)  # bota da missão da rota fica fora dos 6 espaços
    completos = [i for i in finais if i != bota and not itens[str(i)].get("into") and itens[str(i)]["gold"]["total"] >= 2000]
    componentes = [i for i in finais if i != bota and i not in completos]
    inicial = next((c["item"] for c in compras if c["t"] < 60 and itens.get(str(c["item"]), {}).get("gold", {}).get("total", 0) >= 300), None)

    def secao(texto, y):
        d.text(((R[0] + R[2]) // 2, y), texto, font=fonte(40, True), fill=OURO, anchor="mt",
               stroke_width=2, stroke_fill="black")
        return y + 56

    def fila(ids, y, lado, colunas=3, nomes=True):
        """Ícones centrados em colunas, nome por baixo (quebrado em 2 linhas se for comprido)."""
        passo = (R[2] - R[0] - 40) // colunas
        for i, iid in enumerate(ids):
            col, lin = i % colunas, i // colunas
            n = min(colunas, len(ids) - lin * colunas)
            cx = (R[0] + R[2]) // 2 + (col - (n - 1) / 2) * passo
            yy = y + lin * (lado + 86)
            img = icone(f"{DD}/cdn/{versao}/img/item/{iid}.png", f"item_{iid}.png", lado)
            colar(base, item_quadro(img, lado), (int(cx - lado // 2 - 3), yy))
            if nomes:
                nome = itens[str(iid)]["name"]
                if d.textlength(nome, font=fonte(24)) > passo - 12:
                    meio = nome.rfind(" ", 0, len(nome) // 2 + 4)
                    nome = nome[:meio] + "\n" + nome[meio + 1:]
                d.multiline_text((cx, yy + lado + 14), nome, font=fonte(24), fill="white", anchor="ma",
                                 align="center", spacing=2)
        return y + ((len(ids) - 1) // colunas + 1) * (lado + 86)

    iniciais = []  # compras do 1º minuto, tirando as desfeitas (ITEM_UNDO)
    for c in riot["compras"]:
        if c["t"] < 60 and c["tipo"] == "ITEM_PURCHASED":
            iniciais.append(c["item"])
        elif c["t"] < 60 and c["tipo"] == "ITEM_UNDO" and c["item"] in iniciais:
            iniciais.reverse()
            iniciais.remove(c["item"])
            iniciais.reverse()
    iniciais = list(dict.fromkeys(iniciais))
    y = secao("ITENS INICIAIS", R[1] + 112)
    y = fila(iniciais, y, 56, colunas=len(iniciais) or 1) - 10
    # ordem de compra: itens transformados (Seraph) contam pelo minuto do item de origem
    ordem = sorted(completos + ([bota] if bota else []),
                   key=lambda i: hora.get(i, hora.get(TRANSFORMA.get(i), 9e9)))
    y = secao("BUILD", y)
    y = fila(ordem, y, 88) - 10
    if componentes:
        d.text(((R[0] + R[2]) // 2, y + 6), "Fechando no fim: " + " + ".join(itens[str(i)]["name"] for i in componentes),
               font=fonte(24), fill=CINZA, anchor="mt")

    destino = PASTA / "imagens" / projeto / "arte_build.png"
    destino.parent.mkdir(parents=True, exist_ok=True)
    base.convert("RGB").save(destino)
    return destino


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    print(arte(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
