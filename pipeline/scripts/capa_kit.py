"""Capa do vídeo longo no visual do kit (recursos\\kit\\modelos\\capa.html), 1280x720.

Pedido do Bruno (03/11): as capas estavam todas iguais (texto amarelo em cima, quadrado amarelo com a cara em baixo).
Três composições que se alternam de vídeo para vídeo (config\\capas.json guarda as últimas):
  reacao — cara grande num círculo com o aro do tema, texto à esquerda
  placar — splash do campeão + número gigante com as vítimas riscadas (só quando a Riot dá um número forte)
  jogada — frame da jogada inclinado em destaque, cara média, texto numa faixa em baixo
'thumb_layout' no projeto força uma; 'thumb_destaque' (ex.: "7x") e 'thumb_vitima' (ex.: "Bard") forçam o número.
Se o kit falhar, editar.thumbnail() faz a capa antiga.
"""
import json
import subprocess
from collections import Counter
from pathlib import Path

import kit_hf

REGISTO = kit_hf.PASTA / "config" / "capas.json"
ORDEM = ["reacao", "placar", "jogada"]


def destaque(riot, proj):
    """("7x", "Bard", 7) — a vítima mais repetida (≥ 4) ou o multikill maior; None se nada for forte."""
    if proj.get("thumb_destaque"):
        return proj["thumb_destaque"], proj.get("thumb_vitima"), 0
    vit = Counter(e["vitima"] for e in riot.get("kills", []) if "vitima" in e)
    if vit:
        nome, n = vit.most_common(1)[0]
        if n >= 4:
            return f"{n}x", nome, n
    multi = max((e.get("multikill", 0) for e in riot.get("kills", []) if e.get("especial") == "KILL_MULTI"), default=0)
    if multi >= 3:
        return {3: "TRIPLE", 4: "QUADRA", 5: "PENTA"}[multi], None, 0
    return None


def escolher(proj, tem_destaque):
    if proj.get("thumb_layout") in ORDEM:
        return proj["thumb_layout"]
    usados = json.loads(REGISTO.read_text(encoding="utf-8")).get("ultimos", []) if REGISTO.exists() else []
    ultimo = usados[-1] if usados else "reacao"  # todas as capas até 03/11 eram do tipo "reação"
    k = ORDEM.index(ultimo) if ultimo in ORDEM else 0
    for passo in range(1, len(ORDEM) + 1):
        lay = ORDEM[(k + passo) % len(ORDEM)]
        if lay != "placar" or tem_destaque:
            return lay
    return "reacao"


def _tam(linhas, largura, maximo):
    return int(min(maximo, largura / (max(len(l) for l in linhas) * 0.74)))


def capa(proj, riot, frame_jpg, rosto_jpg, destino, pasta_kit):
    """frame_jpg: frame do jogo 1280x720; rosto_jpg: cara recortada (quadrada) ou None. Devolve o layout usado."""
    campeao = proj["campeao"]
    linhas = [l for l in (proj.get("thumb") or f"{campeao}\n{proj['funcao']}").upper().split("\n") if l.strip()][:2]
    d = destaque(riot, proj) if riot else None
    lay = escolher(proj, d is not None)
    if not rosto_jpg and lay in ("reacao", "jogada"):
        lay = "placar" if d else "jogada"
    ficheiros = [(frame_jpg, "frame.jpg")] + ([(rosto_jpg, "rosto.jpg")] if rosto_jpg else [])
    kicker = f'<div class="kicker">{campeao.upper()} {proj["funcao"].upper()} · {proj.get("elo", "").split(" ")[0].upper()}</div>'
    aro = '<div class="abs aro"><img src="rosto.jpg" /></div>' if rosto_jpg else ""

    def texto(largura, maximo):
        px = _tam(linhas, largura, maximo)
        return "".join(f'<div class="t{1 if k == 0 else 2}" style="font-size:{px}px">{l}</div>' for k, l in enumerate(linhas))

    if lay == "reacao":
        corpo = (f'<img class="abs fundo" src="frame.jpg" /><div class="abs veu"></div>{aro}'
                 f'<div class="abs txt">{kicker}<div style="height:18px"></div>{texto(660, 112)}</div>')
    elif lay == "placar":
        from build_card import CACHE, baixar
        _, icone_campeao, _ = kit_hf._ddragon()
        splash = baixar(f"https://ddragon.leagueoflegends.com/cdn/img/champion/splash/{campeao}_0.jpg",
                        CACHE / "img" / f"splash_{campeao}_0.jpg")
        ficheiros.append((splash, "splash.jpg"))
        grande, vitima, n = d
        vits = ""
        if vitima:
            ficheiros.append((icone_campeao(vitima), f"{vitima}.png"))
            vits = "".join(f'<div class="vit"><img src="{vitima}.png" /><div class="x"></div></div>' for _ in range(min(n or 1, 7)))
            vits = f'<div style="margin-top:20px; white-space:nowrap">{vits}</div>'
        corpo = (f'<img class="abs splash" src="splash.jpg" /><div class="abs veu"></div>'
                 f'<div class="abs txt">{kicker}<div class="grande">{grande}</div>{texto(700, 84)}{vits}</div>'
                 + aro.replace('class="abs aro"', 'class="abs aro"'))
    else:  # jogada
        corpo = (f'<img class="abs fundo" src="frame.jpg" /><div class="abs quadro"><img src="frame.jpg" /></div>{aro}'
                 f'<div class="abs faixa"></div><div class="abs txt">{texto(1150, 84)}</div>')
    pasta = kit_hf._montar(pasta_kit / "capa", "capa.html", {"layout": lay, "corpo": corpo}, kit_hf.tema(campeao), ficheiros)
    webm = kit_hf.renderizar([pasta])[0]
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-c:v", "libvpx-vp9", "-i", str(webm),
                    "-frames:v", "1", "-q:v", "2", str(destino)], check=True)
    return lay


def registar(lay):
    reg = json.loads(REGISTO.read_text(encoding="utf-8")) if REGISTO.exists() else {}
    reg["ultimos"] = (reg.get("ultimos", []) + [lay])[-10:]
    REGISTO.write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8")
