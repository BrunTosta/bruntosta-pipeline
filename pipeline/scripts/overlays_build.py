"""Overlays de runas, feitiços, itens e build com DADOS REAIS da Riot (21/11).

Longo (uma camada por cima do vídeo já montado, sem mexer no original):
  1. INÍCIO  — campeão + runas + feitiços (SEM itens: a build final não aparece no começo).
  2. ITEM COMPLETO — aviso pequeno no minuto em que cada item grande foi comprado (≥ 2200 de ouro ou botas finais;
     "desfazer" na loja é respeitado). A build vai crescendo no canto do aviso.
  3. FIM — build final na ordem em que foi completada + KDA, dano, resultado.
Short (seletivo): chip_build(t) = itens completos ATÉ aquele minuto, só quando ajuda a entender o lance.

Ícones e nomes PT-BR: Data Dragon oficial da Riot (cache em recursos/ddragon, via build_card.py).
Cores: config/temas_kit.json do campeão. Fonte: Anton (assets/fonts). Posição: meio-esquerda, longe do HUD.

Uso (teste no longo da MF 19/11, gera versão NOVA ao lado da original):
  .venv\\Scripts\\python.exe scripts\\overlays_build.py longo_mf_19-11
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_card as bc  # noqa: E402

PASTA = Path(__file__).resolve().parent.parent
ANTON = str(PASTA / "assets" / "fonts" / "Anton-Regular.ttf")
TXT = "C:/Windows/Fonts/arialbd.ttf"
TEMAS = json.loads((PASTA / "config" / "temas_kit.json").read_text(encoding="utf-8"))
NOMES_ARVORE = {8000: "PRECISÃO", 8100: "DOMINAÇÃO", 8200: "FEITIÇARIA", 8300: "INSPIRAÇÃO", 8400: "DETERMINAÇÃO"}


def hexrgb(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def tema(campeao):
    t = TEMAS.get(campeao.lower().replace(" ", ""), TEMAS["padrao"])
    return {"cor": hexrgb(t["cor"]), "ouro": hexrgb(t["ouro"]), "brilho": hexrgb(t["brilho"]),
            "fundo": hexrgb(t["vazio"], 228), "funda": hexrgb(t["funda"], 235)}


def fonte(n, anton=True):
    return ImageFont.truetype(ANTON if anton else TXT, n)


def cartao(w, h, tm):
    """Fundo do cartão: gradiente escuro do tema + filete na cor do campeão + sombra suave."""
    sombra = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle([20, 24, w + 20, h + 24], 18, fill=(0, 0, 0, 150))
    sombra = sombra.filter(ImageFilter.GaussianBlur(10))
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    grad = Image.new("RGBA", (w, h))
    gd = ImageDraw.Draw(grad)
    for y in range(h):
        k = y / max(h - 1, 1)
        a, b = tm["funda"], tm["fundo"]
        gd.line([(0, y), (w, y)], fill=tuple(int(a[i] * (1 - k) + b[i] * k) for i in range(4)))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], 16, fill=255)
    c.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 16, outline=tm["ouro"][:3] + (200,), width=2)
    d.rectangle([0, 14, 6, h - 14], fill=tm["cor"])
    sombra.alpha_composite(c, (20, 20))
    return sombra, 20  # (imagem com sombra, margem)


def moldura(ic, tm, lado):
    ic = ic.resize((lado, lado), Image.LANCZOS)
    m = Image.new("RGBA", (lado + 6, lado + 6), tm["ouro"])
    m.alpha_composite(ic, (3, 3))
    return m


class Dados:
    def __init__(self):
        self.versao, self.itens, arvores, feit = bc.dados()
        self.runas = {r["id"]: r for a in arvores for s in a["slots"] for r in s["runes"]}
        self.runas.update({a["id"]: a for a in arvores})
        self.feit = {int(f["key"]): f for f in feit.values()}

    def ic_item(self, iid, lado=64):
        return bc.icone(f"{bc.DD}/cdn/{self.versao}/img/item/{iid}.png", f"item_{iid}.png", lado)

    def ic_runa(self, rid, lado=64):
        return bc.icone(f"{bc.DD}/cdn/img/{self.runas.get(rid, {}).get('icon', '')}", f"runa_{rid}.png", lado)

    def ic_feitico(self, fid, lado=48):
        f = self.feit.get(fid)
        return bc.icone(f"{bc.DD}/cdn/{self.versao}/img/spell/{f['image']['full']}", f["image"]["full"], lado) if f else None

    def ic_campeao(self, nome, lado=120):
        return bc.icone(f"{bc.DD}/cdn/{self.versao}/img/champion/{nome}.png", f"champ_{nome}.png", lado)

    def item_grande(self, iid):
        it = self.itens.get(str(iid), {})
        ouro = it.get("gold", {}).get("total", 0)
        return ouro >= 2200 or ("Boots" in it.get("tags", []) and ouro >= 1000)


def compras_validas(riot):
    """Compras com os 'desfazer' aplicados (mesma lógica do build_card)."""
    out = []
    for c in riot["compras"]:
        if c["tipo"] == "ITEM_UNDO":
            for k in range(len(out) - 1, -1, -1):
                if out[k]["item"] == c["item"]:
                    del out[k]
                    break
        elif c["tipo"] == "ITEM_PURCHASED":
            out.append(c)
    return out


def completos(riot, dd):
    """[(t_jogo, item_id)] dos itens grandes, na ordem real em que foram completados."""
    vistos, res = set(), []
    for c in compras_validas(riot):
        if dd.item_grande(c["item"]) and c["item"] not in vistos:
            vistos.add(c["item"])
            res.append((c["t"], c["item"]))
    return res


# ------------------------------------------------------------------ peças
def png_inicio(riot, dd, destino):
    tm = tema(riot["campeao"])
    W, H = 560, 300
    base, m = cartao(W, H, tm)
    d = ImageDraw.Draw(base)
    nome = dd_nome_campeao(riot["campeao"])
    base.alpha_composite(moldura(dd.ic_campeao(riot["campeao"], 112), tm, 112), (m + 22, m + 22))
    d.text((m + 152, m + 18), nome.upper(), font=fonte(46), fill="white")
    d.text((m + 152, m + 78), f"{riot.get('rota', '').replace('BOTTOM', 'ADC').replace('UTILITY', 'SUPORTE')} · RUNAS DA PARTIDA",
           font=fonte(20, False), fill=tm["ouro"])
    x = m + 152
    for fid in riot["feiticos"]:
        ic = dd.ic_feitico(fid, 40)
        if ic:
            base.alpha_composite(moldura(ic, tm, 40), (x, m + 108))
            x += 52
    r = riot["runas"]
    esc = r["escolhas"]
    chave = dd.runas.get(esc[0], {})
    y = m + 158
    base.alpha_composite(dd.ic_runa(esc[0], 84), (m + 26, y - 6))
    d.text((m + 122, y + 4), chave.get("name", "").upper(), font=fonte(30), fill=tm["brilho"])
    d.text((m + 122, y + 46), f"{NOMES_ARVORE.get(r['primaria'], '')} + {NOMES_ARVORE.get(r['secundaria'], '')}",
           font=fonte(18, False), fill=(220, 220, 230))
    for k, rid in enumerate(esc[1:]):
        base.alpha_composite(dd.ic_runa(rid, 40), (m + 122 + k * 46 + (14 if k >= 3 else 0), y + 76))
    base.save(destino)
    return destino


def dd_nome_campeao(c):
    return {"MissFortune": "Miss Fortune", "MonkeyKing": "Wukong", "KogMaw": "Kog'Maw"}.get(c, c)


def png_item(riot, dd, iid, t_jogo, ja_feitos, destino):
    tm = tema(riot["campeao"])
    W, H = 470, 104
    base, m = cartao(W, H, tm)
    d = ImageDraw.Draw(base)
    base.alpha_composite(moldura(dd.ic_item(iid, 72), tm, 72), (m + 16, m + 13))
    nome = dd.itens.get(str(iid), {}).get("name", str(iid))
    d.text((m + 108, m + 12), f"ITEM COMPLETO · {int(t_jogo) // 60}:{int(t_jogo) % 60:02d}", font=fonte(17, False), fill=tm["ouro"])
    d.text((m + 108, m + 34), nome.upper(), font=fonte(34 if len(nome) < 20 else 26), fill="white")
    for k, j in enumerate(ja_feitos[-6:]):  # a build até aqui, pequenininha
        base.alpha_composite(dd.ic_item(j, 20), (m + W - 16 - (len(ja_feitos[-6:]) - k) * 23, m + 76))
    base.save(destino)
    return destino


def png_final(riot, dd, destino):
    tm = tema(riot["campeao"])
    lista = [i for _, i in completos(riot, dd)]
    extra = [i for i in riot["itens_finais"] if i and i not in lista and dd.itens.get(str(i), {}).get("gold", {}).get("total", 0) > 0
             and "Trinket" not in dd.itens.get(str(i), {}).get("tags", [])]
    finais = (lista + extra)[:6]
    W, H = 600, 250
    base, m = cartao(W, H, tm)
    d = ImageDraw.Draw(base)
    res = "VITÓRIA" if riot.get("vitoria") else "DERROTA"
    d.text((m + 26, m + 14), f"{res} · {riot['kda']}", font=fonte(48), fill=tm["brilho"] if riot.get("vitoria") else (230, 90, 90))
    d.text((m + 26, m + 80), f"{riot.get('dano_campeoes', 0):,} de dano · {riot.get('farm', 0)} de farm · {riot.get('duracao_s', 0) // 60} min".replace(",", "."),
           font=fonte(20, False), fill=(225, 225, 235))
    d.text((m + 26, m + 116), "BUILD FINAL (ordem em que completou)", font=fonte(17, False), fill=tm["ouro"])
    for k, iid in enumerate(finais):
        base.alpha_composite(moldura(dd.ic_item(iid, 74), tm, 74), (m + 24 + k * 92, m + 146))
    base.save(destino)
    return destino


def chip_build(riot, dd, t_jogo, destino, titulo=None):
    """Para Shorts: itens completos até t_jogo (nunca os de depois). Pequeno, para não tapar a jogada.
    Posição testada (21/11): x=(W-w)/2, y=190 = área desfocada acima da faixa do jogo, abaixo da interface do Shorts."""
    tm = tema(riot["campeao"])
    ate = [i for t, i in completos(riot, dd) if t <= t_jogo]
    if not ate:
        return None
    W, H = 96 + 62 * len(ate), 92
    base, m = cartao(W, H, tm)
    d = ImageDraw.Draw(base)
    d.text((m + 18, m + 10), titulo or f"BUILD AOS {int(t_jogo) // 60}:{int(t_jogo) % 60:02d}", font=fonte(16, False), fill=tm["ouro"])
    for k, iid in enumerate(ate):
        base.alpha_composite(moldura(dd.ic_item(iid, 46), tm, 46), (m + 18 + k * 62, m + 34))
    base.save(destino)
    return destino


# ------------------------------------------------------------------ aplicar no longo
def aplicar(video, eventos, destino):
    """eventos: [{"png", "t", "dur", "x", "y"}] em tempo do vídeo final. Entra deslizando da esquerda (0,35 s),
    sai com fade (0,4 s). Áudio copiado. Original intocado."""
    entradas, filtros, ult = ["-i", str(video)], [], "0:v"
    for k, e in enumerate(eventos, 1):
        entradas += ["-loop", "1", "-t", f"{e['dur']:.2f}", "-i", str(e["png"])]
        T, D = e["t"], e["dur"]
        filtros.append(f"[{k}:v]format=rgba,fade=t=in:st=0:d=0.25:alpha=1,fade=t=out:st={D - 0.4:.2f}:d=0.4:alpha=1,"
                       f"setpts=PTS+{T:.3f}/TB[o{k}]")
        x = f"if(lt(t-{T:.3f},0.35),{e['x']}-260+260*(t-{T:.3f})/0.35,{e['x']})"
        filtros.append(f"[{ult}][o{k}]overlay=x='{x}':y={e['y']}:eof_action=pass:enable='between(t,{T:.3f},{T + D:.3f})'[v{k}]")
        ult = f"v{k}"
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *entradas, "-filter_complex", ";".join(filtros),
           "-map", f"[{ult}]", "-map", "0:a", "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "19", "-c:a", "copy",
           "-movflags", "+faststart", str(destino)]
    subprocess.run(cmd, check=True)
    return destino


def mapa_longo_19_11():
    """Reproduz o roteiro do longo da MF 19/11 (longo_dia_19-11.roteiro) para converter tempo da gravação em tempo
    do vídeo final."""
    spec = importlib.util.spec_from_file_location("longo1911", PASTA / "scripts" / "longo_dia_19-11.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    tr, total = mod.roteiro()
    return tr[1:], total  # tr[0] = abertura fria (repete o final): fora do mapa


def rec_para_out(tr, t_rec):
    for s in tr:
        if s["a"] <= t_rec <= s["b"]:
            return s["out"] + (t_rec - s["a"]) * 100 / s["vel"]
    seguintes = [s for s in tr if s["a"] > t_rec]  # caiu num corte: mostra no começo do próximo trecho
    return seguintes[0]["out"] if seguintes else None


def eventos_longo(riot, tr, total, pasta, dd=None):
    """Eventos de overlay para QUALQUER longo: riot = riot_jN.json (dict); tr = trechos do roteiro
    [{a, b, vel, out}] em tempo da gravação (sem a abertura fria); total = duração do vídeo final (s)."""
    dd = dd or Dados()
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    g0 = riot["inicio_jogo_na_gravacao_s"]
    eventos = []
    t_ini = rec_para_out(tr, g0 + 20)  # 20 s de jogo: depois da loja inicial e do gancho
    if t_ini is not None:
        eventos.append({"png": png_inicio(riot, dd, pasta / "inicio.png"), "t": max(t_ini, 12.0), "dur": 7.0, "x": 20, "y": 200})
    feitos = []
    for t_jogo, iid in completos(riot, dd):
        feitos.append(iid)
        t = rec_para_out(tr, g0 + t_jogo)
        if t is None:
            continue
        eventos.append({"png": png_item(riot, dd, iid, t_jogo, list(feitos), pasta / f"item_{iid}.png"),
                        "t": t, "dur": 4.0, "x": 20, "y": 230})
    t_fim = rec_para_out(tr, g0 + riot["duracao_s"] - 1)
    if t_fim:
        eventos.append({"png": png_final(riot, dd, pasta / "final.png"), "t": min(t_fim + 2, total - 9), "dur": 8.0, "x": 20, "y": 210})
    eventos.sort(key=lambda e: e["t"])   # não deixar dois avisos um em cima do outro
    for a, b in zip(eventos, eventos[1:]):
        if b["t"] < a["t"] + a["dur"]:
            b["t"] = a["t"] + a["dur"] + 0.2
    eventos = [e for e in eventos if e["t"] + e["dur"] <= total]
    (pasta / "eventos.json").write_text(json.dumps([{**e, "png": Path(e["png"]).name} for e in eventos], ensure_ascii=False,
                                                   indent=1), encoding="utf-8")
    return eventos


def ler_roteiro(arq):
    """roteiro.json = {"trechos": [{a, b, vel, out, n}], "total": s, "pular": quantos trechos iniciais são abertura fria}.
    Os scripts de montagem do longo gravam este arquivo (montar_ffmpeg); o de 19/11 foi exportado em 21/11."""
    r = json.loads(Path(arq).read_text(encoding="utf-8"))
    return r["trechos"][r.get("pular", 1):], r["total"]


def exportar_roteiro_19_11(destino):
    tr, total = mapa_longo_19_11()
    Path(destino).write_text(json.dumps({"trechos": [{"a": 0, "b": 0, "vel": 100, "out": 0, "n": 0}] + tr, "total": total,
                                         "pular": 1, "origem": "longo_dia_19-11.roteiro()"}, ensure_ascii=False), encoding="utf-8")
    return destino


def longo(video, riot_json, roteiro_json, destino, pasta=None):
    """Genérico: aplica runas/itens/build em qualquer longo já montado. Gera versão NOVA (original intocado)."""
    riot = json.loads(Path(riot_json).read_text(encoding="utf-8"))
    tr, total = ler_roteiro(roteiro_json)
    pasta = pasta or (PASTA / "trabalho" / f"overlays_{Path(video).stem}")
    eventos = eventos_longo(riot, tr, total, pasta)
    aplicar(video, eventos, destino)
    return destino, eventos


def chip_em_short(short_video, riot_json, t_jogo, destino, t_no_short=1.5, dur=3.2, titulo=None):
    """Genérico para Shorts: chip com os itens completos ATÉ t_jogo, na área desfocada acima da faixa do jogo."""
    riot = json.loads(Path(riot_json).read_text(encoding="utf-8"))
    png = chip_build(riot, Dados(), t_jogo, Path(destino).with_suffix(".chip.png"), titulo)
    if not png:
        return None   # nenhum item completo até ali: sem chip (contexto só quando ajuda)
    return aplicar(short_video, [{"png": png, "t": t_no_short, "dur": dur, "x": "(W-w)/2", "y": 190}], destino)


def longo_mf_19_11():
    """Mantido para refazer a v2 de 19/11 (agora via o caminho genérico)."""
    rot = PASTA / "trabalho" / "longo_2026-11-19" / "roteiro.json"
    if not rot.exists():
        exportar_roteiro_19_11(rot)
    return longo(PASTA / "saida" / "longo_2026-11-19" / "longo_mf_quadra_19-11.mp4",
                 PASTA / "trabalho" / "2026-11-19_18-45-35" / "riot_j3.json", rot,
                 PASTA / "saida" / "longo_2026-11-19" / "longo_mf_19-11_v2_build.mp4",
                 PASTA / "trabalho" / "overlays_mf_19-11")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["longo"]:          # overlays_build.py longo <video> <riot_jN.json> <roteiro.json> <destino.mp4>
        d, ev = longo(*a[1:5])
        print(d, len(ev), "eventos")
    elif a[:1] == ["short"]:        # overlays_build.py short <short.mp4> <riot_jN.json> <t_jogo_s> <destino.mp4>
        print(chip_em_short(a[1], a[2], float(a[3]), a[4]))
    elif a[:1] == ["eventos"]:      # overlays_build.py eventos <riot_jN.json> <roteiro.json> <pasta>  (só gera, sem render)
        r = json.loads(Path(a[1]).read_text(encoding="utf-8"))
        tr, total = ler_roteiro(a[2])
        for e in eventos_longo(r, tr, total, a[3]):
            print(f"  {int(e['t']) // 60}:{int(e['t']) % 60:02d}  {Path(e['png']).name}")
    elif sys.argv[1:] == ["longo_mf_19-11"]:
        d, ev = longo_mf_19_11()
        for e in ev:
            print(f"  {int(e['t']) // 60}:{int(e['t']) % 60:02d}  {Path(e['png']).name}")
        print(d)
    elif sys.argv[1:2] == ["pecas"]:
        proj = PASTA / "trabalho" / "2026-11-19_18-45-35"
        riot = json.loads((proj / "riot_j3.json").read_text(encoding="utf-8"))
        dd = Dados()
        p = PASTA / "trabalho" / "overlays_mf_19-11"
        p.mkdir(exist_ok=True)
        png_inicio(riot, dd, p / "inicio.png")
        png_final(riot, dd, p / "final.png")
        t, i = completos(riot, dd)[2]
        png_item(riot, dd, i, t, [x for _, x in completos(riot, dd)[:3]], p / "item_teste.png")
        chip_build(riot, dd, 1640, p / "chip_short.png")
        print(p, [(int(t), dd.itens[str(i)]["name"]) for t, i in completos(riot, dd)])
