"""Gráfico de DANO EM CAMPEÕES das 10 pessoas da partida (26/11, teste pedido pelo Bruno a partir da referência JB Sniper).

Dados: API da Riot (match-v5) pelo match_id do riot_jN.json — nada inventado (regra 9). Ícones do Data Dragon (cache em
recursos/ddragon, igual ao build_card.py). Cores: noite roxa + ouro do canal; o Bruno em destaque.
Uso: .venv\\Scripts\\python.exe -X utf8 scripts\\grafico_dano.py trabalho/<proj>/riot_jN.json saida.png
Experimento: não é padrão.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rede_ipv4  # noqa: E402,F401
import riot  # noqa: E402
from build_card import DD, baixar, CACHE  # noqa: E402

PASTA = Path(__file__).resolve().parent.parent
ANTON = str(PASTA / "assets" / "fonts" / "Anton-Regular.ttf")
ARIAL = "C:/Windows/Fonts/arialbd.ttf"
NOITE, OURO, BRILHO = (11, 3, 24), (200, 170, 110), (255, 216, 74)
ALIADO, INIMIGO = (88, 150, 255), (235, 80, 90)


def grafico(riot_json, destino):
    r = json.loads(Path(riot_json).read_text(encoding="utf-8"))
    m = riot.pedir(f"/lol/match/v5/matches/{r['match_id']}")["info"]
    eu = riot.puuid()
    meu_time = next(p["teamId"] for p in m["participants"] if p["puuid"] == eu)
    ps = sorted(m["participants"], key=lambda p: -p["totalDamageDealtToChampions"])
    versao = sorted((CACHE).glob("1*"), key=lambda p: [int(x) for x in p.name.split(".")])[-1].name
    W, H = 1920, 1080
    img = Image.new("RGBA", (W, H), NOITE + (255,))
    d = ImageDraw.Draw(img)
    for y in range(H):                      # brilho roxo suave atrás
        a = int(60 * (1 - abs(y - H / 2) / (H / 2)))
        d.line([(0, y), (W, y)], fill=(60, 20, 110, a))
    f_t, f_n, f_v = ImageFont.truetype(ANTON, 92), ImageFont.truetype(ARIAL, 30), ImageFont.truetype(ANTON, 40)
    d.text((W / 2, 70), "DANO EM CAMPEÕES", font=f_t, fill=BRILHO, anchor="mt", stroke_width=4, stroke_fill=(30, 10, 20))
    vmax = ps[0]["totalDamageDealtToChampions"]
    x0, y0, bh, gap, wmax = 420, 200, 64, 18, 1160
    for i, p in enumerate(ps):
        y = y0 + i * (bh + gap)
        nome = {"FiddleSticks": "Fiddlesticks"}.get(p["championName"], p["championName"])   # a match-v5 escreve diferente do Data Dragon
        ic = CACHE / "img" / f"campeao_{nome}.png"
        baixar(f"{DD}/cdn/{versao}/img/champion/{nome}.png", ic)
        icon = Image.open(ic).convert("RGBA").resize((bh, bh))
        img.alpha_composite(icon, (x0 - bh - 20, y))
        sou = p["puuid"] == eu
        cor = BRILHO if sou else (ALIADO if p["teamId"] == meu_time else INIMIGO)
        w = max(8, int(wmax * p["totalDamageDealtToChampions"] / vmax))
        d.rounded_rectangle([x0, y + 8, x0 + w, y + bh - 8], radius=10, fill=cor + (255,))
        if sou:
            d.rounded_rectangle([x0 - bh - 28, y - 6, x0 + wmax + 190, y + bh + 6], radius=14, outline=BRILHO, width=4)
        rot = f"{p['kills']}/{p['deaths']}/{p['assists']}"
        d.text((x0 - bh - 40, y + bh / 2), ("BRUNO · " if sou else "") + rot, font=f_n, fill=(255, 255, 255), anchor="rm")
        d.text((x0 + w + 18, y + bh / 2), f"{p['totalDamageDealtToChampions']:,}".replace(",", "."), font=f_v,
               fill=(255, 255, 255), anchor="lm", stroke_width=2, stroke_fill=(20, 5, 30))
    lg = ImageFont.truetype(ARIAL, 26)
    for k, (txt, c) in enumerate((("SEU TIME", ALIADO), ("TIME INIMIGO", INIMIGO))):
        xx = W - 520 + k * 250
        d.rounded_rectangle([xx, 1010, xx + 34, 1036], radius=6, fill=c + (255,))
        d.text((xx + 46, 1023), txt, font=lg, fill=(255, 255, 255), anchor="lm")
    d.text((60, H - 44), "DADOS OFICIAIS DA RIOT · PARTIDA " + r["match_id"], font=ImageFont.truetype(ARIAL, 22),
           fill=OURO, anchor="lm")
    img.convert("RGB").save(destino)
    return destino


if __name__ == "__main__":
    print(grafico(sys.argv[1], sys.argv[2]))
