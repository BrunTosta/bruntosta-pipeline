"""Painel da build (runas + feitiços + itens finais) para pôr por cima do vídeo longo.

Uso: .venv\\Scripts\\python.exe scripts\\build_card.py <projeto>
Lê trabalho\\<projeto>\\riot.json (riot.py) e grava trabalho\\<projeto>\\build.png (RGBA 1920x1080, painel à esquerda,
longe do HUD). Ícones e nomes em PT-BR do Data Dragon da Riot, guardados em recursos\\ddragon\\ para não descarregar 2x.
"""
import json
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from animacoes import anim_item, anim_painel

PASTA = Path(__file__).resolve().parent.parent
CACHE = PASTA / "recursos" / "ddragon"
DD = "https://ddragon.leagueoflegends.com"
FONTE = "C:/Windows/Fonts/impact.ttf"
FONTE_TXT = "C:/Windows/Fonts/arialbd.ttf"
OURO = (255, 215, 0)


def baixar(url, destino):
    if not destino.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "bruntosta-pipeline/1.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            destino.write_bytes(r.read())
    return destino


def dados():
    versao = json.loads(urllib.request.urlopen(f"{DD}/api/versions.json", timeout=30).read())[0]
    j = lambda nome: json.loads(baixar(f"{DD}/cdn/{versao}/data/pt_BR/{nome}.json", CACHE / versao / f"{nome}.json")
                                .read_text(encoding="utf-8"))
    return versao, j("item")["data"], j("runesReforged"), j("summoner")["data"]


def icone(url, nome, lado):
    try:
        return Image.open(baixar(url, CACHE / "img" / nome)).convert("RGBA").resize((lado, lado), Image.LANCZOS)
    except Exception:  # runa/item novo que o Data Dragon ainda não tem: quadrado vazio
        return Image.new("RGBA", (lado, lado), (40, 40, 60, 255))


def painel(riot, destino, titulo="BUILD"):
    versao, itens, arvores, feiticos = dados()
    runas = {r["id"]: r for a in arvores for s in a["slots"] for r in s["runes"]}
    runas.update({a["id"]: a for a in arvores})
    feit = {int(f["key"]): f for f in feiticos.values()}

    W, H = 600, 530
    p = Image.new("RGBA", (W, H), (12, 10, 30, 215))
    d = ImageDraw.Draw(p)
    d.rectangle([0, 0, W - 1, H - 1], outline=OURO, width=5)
    grande, media, pequena = ImageFont.truetype(FONTE, 56), ImageFont.truetype(FONTE, 34), ImageFont.truetype(FONTE_TXT, 22)
    d.text((W // 2, 22), titulo, font=grande, fill=OURO, anchor="mt", stroke_width=3, stroke_fill="black")

    # runas: principal grande + 3 menores, secundária com 2
    r = riot["runas"]
    esc = r["escolhas"]
    y = 100
    d.text((24, y), "RUNAS", font=media, fill="white")
    y += 44
    chave = runas.get(esc[0], {})
    ics = []  # ícones à parte do fundo: na animação aparecem um a um (animacoes.anim_painel)
    ics.append((icone(f"{DD}/cdn/img/{chave.get('icon', '')}", f"runa_{esc[0]}.png", 96), (24, y)))
    d.text((132, y + 30), chave.get("name", "?").upper(), font=media, fill=OURO)
    y += 108
    for k, rid in enumerate(esc[1:]):  # só ícones: os nomes não cabem e quem joga reconhece-os
        x = 24 + k * 112 + (24 if k >= 3 else 0)  # espaço entre a árvore principal e a secundária
        ics.append((icone(f"{DD}/cdn/img/{runas.get(rid, {}).get('icon', '')}", f"runa_{rid}.png", 72), (x, y)))
    nomes = {8200: "FEITIÇARIA", 8300: "INSPIRAÇÃO", 8100: "DOMINAÇÃO", 8000: "PRECISÃO", 8400: "DETERMINAÇÃO"}
    d.text((24 + 168, y + 82), nomes.get(r["primaria"], ""), font=pequena, fill=OURO, anchor="mt")
    d.text((24 + 3 * 112 + 24 + 92, y + 82), nomes.get(r["secundaria"], ""), font=pequena, fill=OURO, anchor="mt")
    y += 120

    # feitiços + itens finais
    d.text((24, y), "ITENS", font=media, fill="white")
    for k, fid in enumerate(riot["feiticos"]):
        f = feit.get(fid)
        if f:
            ics.append((icone(f"{DD}/cdn/{versao}/img/spell/{f['image']['full']}", f["image"]["full"], 44),
                        (W - 24 - 44 * (2 - k) - 8 * (1 - k), y - 4)))
    y += 50
    finais = [i for i in riot["itens_finais"] if itens.get(str(i), {}).get("gold", {}).get("total", 0) > 0
              and "Trinket" not in itens.get(str(i), {}).get("tags", [])]
    finais.sort(key=lambda i: -itens[str(i)]["gold"]["total"])  # itens completos primeiro
    for k, iid in enumerate(finais[:6]):
        x = 24 + k * 94
        it = icone(f"{DD}/cdn/{versao}/img/item/{iid}.png", f"item_{iid}.png", 80)
        ImageDraw.Draw(it).rectangle([0, 0, 79, 79], outline=OURO, width=2)
        ics.append((it, (x, y)))
        d.rectangle([x, y, x + 79, y + 79], outline=(90, 80, 40), width=2)  # encaixe vazio antes do item aparecer

    estatico = p.copy()
    for im, pos in ics:
        estatico.alpha_composite(im, pos)
    fundo = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    fundo.alpha_composite(estatico, (40, 230))  # meio-esquerda: longe do placar, minimapa e barra de itens
    fundo.save(destino)
    anim_painel(p, ics, destino.parent / "anim_build", x=40, y=230)
    return [itens.get(str(i), {}).get("name", str(i)) for i in finais], [runas.get(x, {}).get("name", str(x)) for x in esc]


def avisos_de_item(riot, pasta):
    """Um aviso "NOVO ITEM" por item grande comprado (≥ 2200 de ouro ou botas finais) → build.json para o editar.py."""
    versao, itens, _, _ = dados()
    fonte, pequena = ImageFont.truetype(FONTE, 40), ImageFont.truetype(FONTE, 26)
    avisos = []
    compras = []
    for c in riot["compras"]:  # "desfazer" na loja anula a última compra desse item
        if c["tipo"] == "ITEM_UNDO":
            for k in range(len(compras) - 1, -1, -1):
                if compras[k]["item"] == c["item"]:
                    del compras[k]
                    break
        elif c["tipo"] == "ITEM_PURCHASED":
            compras.append(c)
    for c in compras:
        it = itens.get(str(c["item"]), {})
        if c["tipo"] != "ITEM_PURCHASED" or not (it.get("gold", {}).get("total", 0) >= 2200 or
                                                 ("Boots" in it.get("tags", []) and it.get("gold", {}).get("total", 0) >= 1000)):
            continue
        p = Image.new("RGBA", (600, 120), (12, 10, 30, 215))
        d = ImageDraw.Draw(p)
        d.rectangle([0, 0, 599, 119], outline=OURO, width=4)
        p.alpha_composite(icone(f"{DD}/cdn/{versao}/img/item/{c['item']}.png", f"item_{c['item']}.png", 92), (14, 14))
        d.text((124, 18), "NOVO ITEM", font=pequena, fill=OURO)
        d.text((124, 52), it["name"].upper(), font=fonte if len(it["name"]) < 22 else pequena, fill="white")
        fundo = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
        juntos = sum(1 for a in avisos if c["t"] - a["t_jogo"] < 30)  # comprados na mesma ida à base: empilhar
        fundo.alpha_composite(p, (40, 230 + 132 * juntos))
        nome = f"item_{len(avisos) + 1}.png"
        fundo.save(pasta / nome)
        anim = anim_item(CACHE / "img" / f"item_{c['item']}.png", it["name"], pasta / f"anim_item_{len(avisos) + 1}",
                         semente=len(avisos) + 1)
        avisos.append({"t_jogo": c["t"], "png": nome, "item": it["name"],
                       "anim": {**anim, "dir": Path(anim["dir"]).name}})
    return avisos


if __name__ == "__main__":
    pasta = PASTA / "trabalho" / sys.argv[1]
    riot = json.loads((pasta / "riot.json").read_text(encoding="utf-8"))
    itens, runas = painel(riot, pasta / "build.png", sys.argv[2] if len(sys.argv) > 2 else "BUILD")
    avisos = avisos_de_item(riot, pasta)
    (pasta / "build.json").write_text(json.dumps({"painel": "build.png", "itens": avisos, "anim_painel":
                                                  {"dir": "anim_build", "dur": 9.0, "x": 40 - 120, "y": 230 - 120}},
                                                 ensure_ascii=False, indent=1),
                                      encoding="utf-8")
    print("Avisos de item:", ", ".join(f"{a['item']} ({int(a['t_jogo']) // 60}:{int(a['t_jogo']) % 60:02d})" for a in avisos))
    print("Itens:", ", ".join(itens))
    print("Runas:", ", ".join(runas))
