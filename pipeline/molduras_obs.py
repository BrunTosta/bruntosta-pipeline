"""Molduras de Seleção e Pós-jogo no OBS (aprovadas 09/12 v2: neutras, vidro, minimalistas).
python molduras_obs.py            → gera as imagens e cria/atualiza as cenas "Seleção" e "Pós-jogo" (não mexe na cena BrunTosta)
python molduras_obs.py pos        → busca a última partida na Riot e preenche o painel do pós-jogo (+ fundo com a splash do campeão)
python molduras_obs.py rita "texto" → troca a pergunta da Rita na barra de baixo
Ordem das camadas: fonte (cliente / webcam) embaixo → moldura PNG com 'janelas' transparentes arredondadas → textos."""
import json, sys
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

P = Path(__file__).resolve().parent
A = P / "assets" / "obs" / "molduras"; TX = P / "trabalho" / "molduras"
CW, CH = 2560, 1440
FONTE = "C:/Windows/Fonts/bahnschrift.ttf"
SEL = dict(cam=(107, 200, 853, 1067), cli=(1040, 200, 1440, 1035), barra=(107, 1300, 2346, 104))
POS = dict(cam=(107, 200, 1333, 1000), painel=(1507, 200, 946, 1000), barra=(107, 1300, 2346, 104))
CLI_FRAC = (0.25, 0.0833, 0.25, 0.278)       # corte do cliente (esq, topo, dir, baixo): só o centro da seleção


def fnt(t):
    f = ImageFont.truetype(FONTE, t)
    try:
        f.set_variation_by_name("Bold")
    except Exception:
        pass
    return f


def fundo(splash=None):
    if splash and Path(splash).exists():
        im = Image.open(splash).convert("RGB")
    else:
        im = Image.open(P / "recursos/ddragon/img/splash_Veigar_8.jpg").convert("RGB")
    esc = max(CW / im.width, CH / im.height); im = im.resize((int(im.width * esc) + 1, int(im.height * esc) + 1))
    im = im.crop((0, 0, CW, CH)).filter(ImageFilter.GaussianBlur(40))
    a = np.asarray(im).astype(np.float32); g = a.mean(2, keepdims=True)
    a = (a * 0.4 + g * 0.6) * 0.42
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


def janela(d, mask, box, rad=30, borda=True):
    x, y, w, h = box
    ImageDraw.Draw(mask).rounded_rectangle((x, y, x + w, y + h), rad, fill=0)
    if borda:
        d.rounded_rectangle((x - 2, y - 2, x + w + 2, y + h + 2), rad + 2, outline=(255, 255, 255, 64), width=3)


def vidro(base, box, rad, alfa=0.35):
    x, y, w, h = box
    reg = base.crop((x, y, x + w, y + h)).filter(ImageFilter.GaussianBlur(24))
    reg = Image.eval(reg.convert("RGB"), lambda v: int(v * (1 - alfa))).convert("RGBA")
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), rad, fill=255)
    base.paste(reg, (x, y), m)
    ImageDraw.Draw(base).rounded_rectangle((x, y, x + w, y + h), rad, outline=(255, 255, 255, 40), width=2)


def cabecalho(d, extra=None):
    d.text((107, 80), "BRUNTOSTA", font=fnt(53), fill=(255, 255, 255, 235))
    d.ellipse((430, 104, 448, 122), fill=(235, 80, 80, 255))
    d.text((462, 92), "gravando", font=fnt(37), fill=(255, 255, 255, 150))
    if extra:
        d.text(extra[0], extra[1], font=fnt(45), fill=(255, 255, 255, 150))


def moldura(tipo, splash=None):
    base = fundo(splash); cfg = SEL if tipo == "sel" else POS
    vidro(base, cfg["barra"], 52)
    if tipo == "pos":
        vidro(base, cfg["painel"], 34)
    d = ImageDraw.Draw(base)
    mask = Image.new("L", (CW, CH), 255)
    janela(d, mask, cfg["cam"])
    if tipo == "sel":
        janela(d, mask, cfg["cli"], rad=18)
        cabecalho(d, ((1040, 88), "seleção de campeão"))
    else:
        cabecalho(d)
        x, y = cfg["painel"][:2]
        d.text((x + 53, y + 40), "fim de jogo", font=fnt(40), fill=(255, 255, 255, 150))
        for k, lab in enumerate(("dano", "farm", "duração")):
            d.text((x + 360, y + 517 + k * 107), lab, font=fnt(40), fill=(255, 255, 255, 150))
    base.putalpha(Image.fromarray(np.minimum(np.asarray(base.split()[-1]), np.asarray(mask))))
    out = A / f"moldura_{tipo}.png"; base.save(out); return out


def escreve(nome, txt):
    TX.mkdir(parents=True, exist_ok=True); (TX / nome).write_text(txt, encoding="utf-8")


def texto_obs(o, cena, nome, arquivo, x, y, tam, opac=100):
    conf = {"read_from_file": True, "file": str(TX / arquivo).replace("\\", "/"),
            "font": {"face": "Bahnschrift", "size": tam, "style": "Bold", "flags": 1},
            "color": 0xFFFFFFFF, "opacity": opac, "antialiasing": True}
    if nome in [i["inputName"] for i in o.req("GetInputList")["inputs"]]:
        o.req("SetInputSettings", {"inputName": nome, "inputSettings": conf})
        iid = o.req("GetSceneItemId", {"sceneName": cena, "sourceName": nome})["sceneItemId"]
    else:
        iid = o.req("CreateInput", {"sceneName": cena, "inputName": nome, "inputKind": "text_gdiplus_v3", "inputSettings": conf})["sceneItemId"]
    o.req("SetSceneItemTransform", {"sceneName": cena, "sceneItemId": iid, "sceneItemTransform": {"positionX": x, "positionY": y}})


def item(o, cena, fonte, box, crop=None):
    ids = {i["sourceName"]: i["sceneItemId"] for i in o.req("GetSceneItemList", {"sceneName": cena})["sceneItems"]}
    iid = ids.get(fonte) or o.req("CreateSceneItem", {"sceneName": cena, "sourceName": fonte})["sceneItemId"]
    x, y, w, h = box
    t = {"positionX": x, "positionY": y, "boundsType": "OBS_BOUNDS_STRETCH", "boundsWidth": w, "boundsHeight": h}
    if crop:
        t.update(crop)
    o.req("SetSceneItemTransform", {"sceneName": cena, "sceneItemId": iid, "sceneItemTransform": t})
    return iid


def imagem(o, cena, nome, arq):
    if nome in [i["inputName"] for i in o.req("GetInputList")["inputs"]]:
        o.req("SetInputSettings", {"inputName": nome, "inputSettings": {"file": str(arq).replace("\\", "/")}})
        return o.req("GetSceneItemId", {"sceneName": cena, "sourceName": nome})["sceneItemId"]
    return o.req("CreateInput", {"sceneName": cena, "inputName": nome, "inputKind": "image_source",
                                 "inputSettings": {"file": str(arq).replace("\\", "/")}})["sceneItemId"]


def corte_cam(larg_alvo, alt_alvo, cx=1110, W=1920, H=1080):
    """corta a webcam 1920x1080 na proporção da janela, centrada no rosto (cx igual às Etapas)."""
    w = int(H * larg_alvo / alt_alvo)
    if w <= W:
        l = int(min(max(cx - w / 2, 0), W - w)); return {"cropLeft": l, "cropRight": W - w - l, "cropTop": 0, "cropBottom": 0}
    h = int(W * alt_alvo / larg_alvo); return {"cropLeft": 0, "cropRight": 0, "cropTop": (H - h) // 2, "cropBottom": (H - h) // 2}


def montar():
    from obs_cmd import Cmd
    A.mkdir(parents=True, exist_ok=True)
    ms, mp = moldura("sel"), moldura("pos")
    escreve("rita_pergunta.txt", "Rita  ·  O Veigar funciona nessa composição?")
    escreve("rita_pergunta_pos.txt", "Rita  ·  O que decidiu essa partida?")
    for n, t in (("pos_resultado.txt", "● Vitória"), ("pos_linha.txt", "Veigar top  ·  vs Malphite"), ("pos_kda.txt", "8 / 5 / 12"),
                 ("pos_dano.txt", "23.793"), ("pos_farm.txt", "235"), ("pos_duracao.txt", "31:55")):
        if not (TX / n).exists():
            escreve(n, t)
    o = Cmd(); cenas = [s["sceneName"] for s in o.req("GetSceneList")["scenes"]]
    for c in ("Seleção", "Pós-jogo"):
        if c not in cenas:
            o.req("CreateScene", {"sceneName": c})
    # tamanho real do cliente (se aberto); senão 1600x900
    sw, sh = 1600, 900
    try:
        t = o.req("GetSceneItemTransform", {"sceneName": "BrunTosta", "sceneItemId": o.req("GetSceneItemId", {"sceneName": "BrunTosta", "sourceName": "Client 2"})["sceneItemId"]})["sceneItemTransform"]
        if t["sourceWidth"]:
            sw, sh = t["sourceWidth"], t["sourceHeight"]
    except Exception:
        pass
    # 12/12 (Bruno, na live): o corte do centro escondia os dois times e quebrava quando o cliente mudava de tamanho.
    # Agora o cliente inteiro, encaixado na janela sem distorcer (faixas escuras em cima e embaixo).
    iid = item(o, "Seleção", "Client 2", SEL["cli"], {"cropLeft": 0, "cropTop": 0, "cropRight": 0, "cropBottom": 0})
    o.req("SetSceneItemTransform", {"sceneName": "Seleção", "sceneItemId": iid, "sceneItemTransform": {
        "boundsType": "OBS_BOUNDS_SCALE_INNER", "boundsAlignment": 0}})
    item(o, "Seleção", "Cam", SEL["cam"], corte_cam(SEL["cam"][2], SEL["cam"][3]))
    imagem(o, "Seleção", "Moldura seleção", ms)
    texto_obs(o, "Seleção", "Rita pergunta (seleção)", "rita_pergunta.txt", 157, 1322, 45)
    item(o, "Pós-jogo", "Cam", POS["cam"], corte_cam(POS["cam"][2], POS["cam"][3], cx=960))
    imagem(o, "Pós-jogo", "Moldura pós-jogo", mp)
    x, y = POS["painel"][:2]
    for nome, arq, dx, dy, tam, op in (("Pós resultado", "pos_resultado.txt", 53, 95, 59, 100), ("Pós linha", "pos_linha.txt", 53, 195, 43, 60),
                                       ("Pós KDA", "pos_kda.txt", 53, 255, 147, 100), ("Pós dano", "pos_dano.txt", 53, 500, 72, 100),
                                       ("Pós farm", "pos_farm.txt", 53, 607, 72, 100), ("Pós duração", "pos_duracao.txt", 53, 714, 72, 100)):
        texto_obs(o, "Pós-jogo", nome, arq, x + dx, y + dy, tam, op)
    texto_obs(o, "Pós-jogo", "Rita pergunta (pós)", "rita_pergunta_pos.txt", 157, 1322, 45)
    # áudio: as cenas novas não precisam de fontes de áudio (as globais/da cena principal seguem gravando pelas faixas)
    print("cenas prontas; cliente medido em", sw, "x", sh)


def pos():
    sys.path.insert(0, str(P / "scripts"))
    import riot  # noqa
    pid = riot.puuid(); mid = riot.partidas(pid, n=1)[0]; r = riot.resumo(mid, pid)
    adv = (r.get("adversario_rota") or "").split(" ")[0]
    escreve("pos_resultado.txt", "● Vitória" if r["vitoria"] else "● Derrota")
    rota = {"TOP": "top", "JUNGLE": "jungle", "MIDDLE": "mid", "BOTTOM": "adc", "UTILITY": "suporte"}.get(r.get("rota", ""), "")
    escreve("pos_linha.txt", f"{r['campeao']} {rota}" + (f"  ·  vs {adv}" if adv else ""))
    escreve("pos_kda.txt", r["kda"].replace("/", " / "))
    escreve("pos_dano.txt", f"{r['dano_campeoes']:,}".replace(",", "."))
    escreve("pos_farm.txt", str(r["farm"]))
    d = int(r["duracao_s"]); escreve("pos_duracao.txt", f"{d // 60}:{d % 60:02d}")
    sp = P / "recursos/ddragon/img" / f"splash_{r['campeao']}_0.jpg"
    if not sp.exists():
        import urllib.request
        urllib.request.urlretrieve(f"https://ddragon.leagueoflegends.com/cdn/img/champion/splash/{r['campeao']}_0.jpg", sp)
    mp = moldura("pos", sp)
    from obs_cmd import Cmd
    Cmd().req("SetInputSettings", {"inputName": "Moldura pós-jogo", "inputSettings": {"file": str(mp).replace("\\", "/")}})
    print("pós-jogo:", r["campeao"], r["kda"], "vitória" if r["vitoria"] else "derrota")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "pos":
        pos()
    elif len(sys.argv) > 2 and sys.argv[1] in ("rita", "rita_pos"):
        escreve("rita_pergunta.txt" if sys.argv[1] == "rita" else "rita_pergunta_pos.txt", "Rita  ·  " + sys.argv[2])
    else:
        montar()
