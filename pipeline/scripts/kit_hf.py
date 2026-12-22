"""Camada do kit (herk-edit-kit / HyperFrames + GSAP) para o vídeo longo: cards e transições com o tema do campeão.

SOMA ao que já existe (build_card.py, animacoes.py, textos do editar.py) — não substitui nada (pedido do Bruno, 03/11).
Se o Node ou o HyperFrames faltarem, disponivel() devolve False e o editar.py faz o vídeo como antes.

  multikill(...)  → card "DOUBLE KILL" com retrato, vítimas riscadas e "Vayne + Bard em 5 segundos" (dados da Riot)
  transicao(...)  → salto no tempo entre blocos: faixas varrem a tela, "10:48 ➜ 14:29 · 3 MIN DEPOIS", card com o
                    que mudou (KDA, kills, itens). Versão curta (só a varredura) para saltos pequenos.
  renderizar(...) → WebM com transparência (cache: só volta a renderizar se o HTML mudar)

Modelos em recursos\\kit\\modelos\\, cores em config\\temas_kit.json, Node em recursos\\node\\, kit em recursos\\herk-edit-kit\\.
Teste isolado: .venv\\Scripts\\python.exe scripts\\kit_hf.py <projeto>  (gera em trabalho\\<projeto>\\kit\\ um card por multikill)
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent
NODE = PASTA / "recursos" / "node"
HF = PASTA / "recursos" / "herk-edit-kit" / "node_modules" / ".bin" / "hyperframes.cmd"
KIT = PASTA / "recursos" / "kit"
TEMAS = json.loads((PASTA / "config" / "temas_kit.json").read_text(encoding="utf-8"))
MULTI = {2: "DOUBLE KILL", 3: "TRIPLE KILL", 4: "QUADRA KILL", 5: "PENTA KILL"}
CORTE_COMPLETA, CORTE_CURTA = 0.8, 0.42  # segundo da transição em que a tela está tapada (é aí que se corta)
DUR_COMPLETA, DUR_CURTA = 4.5, 1.0


def disponivel():
    return (NODE / "node.exe").exists() and HF.exists()


def tema(campeao):
    t = TEMAS.get(campeao.lower().replace(" ", "").replace("'", ""), TEMAS["padrao"])
    return {k: v for k, v in t.items() if not k.startswith("_")}


def mmss(seg):
    seg = max(0, int(seg))
    return f"{seg // 60}:{seg % 60:02d}"


def _ddragon():
    from build_card import CACHE, DD, baixar, dados
    versao, itens, _, _ = dados()
    def icone_campeao(nome):
        return baixar(f"{DD}/cdn/{versao}/img/champion/{nome}.png", CACHE / "img" / f"champ_{nome}.png")
    def icone_item(iid):
        return baixar(f"{DD}/cdn/{versao}/img/item/{iid}.png", CACHE / "img" / f"item_{iid}.png")
    return itens, icone_campeao, icone_item


def _montar(destino, modelo, campos, tema_, ficheiros):
    """Pasta pronta a renderizar: index.html preenchido + gsap + ícones."""
    destino.mkdir(parents=True, exist_ok=True)
    html = (KIT / "modelos" / modelo).read_text(encoding="utf-8")
    for k, v in tema_.items():
        html = html.replace(f"__{k}__", json.dumps(v) if isinstance(v, (list, bool)) else str(v))
    for k, v in campos.items():
        html = html.replace(f"__{k}__", v)
    (destino / "index.html").write_text(html, encoding="utf-8")
    shutil.copy(KIT / "gsap.min.js", destino / "gsap.min.js")
    for origem, nome in ficheiros:
        shutil.copy(origem, destino / nome)
    return destino


def _kda(riot, t):
    k = sum(1 for e in riot.get("kills", []) if "vitima" in e and e["t"] <= t)
    m = sum(1 for e in riot.get("mortes", []) if e["t"] <= t)
    a = sum(1 for e in riot.get("assists", []) if e["t"] <= t)
    return f"{k}/{m}/{a}"


def multikill(pasta_kit, riot, t_multi, n, kicker):
    """Card do multikill que a Riot marcou no segundo de jogo t_multi (as n últimas kills até lá)."""
    _, icone_campeao, _ = _ddragon()
    kills = [e for e in riot.get("kills", []) if "vitima" in e and e["t"] <= t_multi + 0.5][-n:]
    vitimas = [e["vitima"] for e in kills]
    span = kills[-1]["t"] - kills[0]["t"] if len(kills) > 1 else 0
    nomes = " + ".join(vitimas) if len(vitimas) <= 2 else ", ".join(vitimas[:-1]) + " + " + vitimas[-1]
    detalhe = f"{nomes} em {max(1, round(span))} segundos" if span >= 1 else nomes
    campeao = riot["campeao"]
    ficheiros = [(icone_campeao(campeao), f"{campeao}.png")] + [(icone_campeao(v), f"{v}.png") for v in set(vitimas)]
    campos = {"campeao": campeao, "kicker": kicker.upper(), "heroi": MULTI.get(n, f"{n} KILLS"), "detalhe": detalhe,
              "vitimas": "".join(f'<div class="vitima"><img src="{v}.png" /><div class="x"></div></div>' for v in vitimas)}
    return _montar(pasta_kit / f"multi_{int(t_multi)}", "multikill.html", campos, tema(campeao), ficheiros)


def transicao(pasta_kit, riot, t0, t1, curto=False, card=True):
    """Salto do segundo de jogo t0 para t1. Devolve (pasta, corte_s, dur_s)."""
    campeao = riot["campeao"]
    itens, icone_campeao, icone_item = _ddragon()
    ficheiros = [(icone_campeao(campeao), f"{campeao}.png")]
    linhas = []
    if not curto:
        kda0, kda1 = _kda(riot, t0), _kda(riot, t1)
        if kda0 != kda1:
            linhas.append(f'<div class="linha"><div class="tag">KDA</div>{kda0} <span class="seta">&#10140;</span> {kda1}</div>')
        vit = [e["vitima"] for e in riot.get("kills", []) if "vitima" in e and t0 < e["t"] <= t1]
        if vit:
            ics = "".join(f'<div class="ic"><img src="{v}.png" /><div class="x"></div></div>' for v in vit[:4])
            ficheiros += [(icone_campeao(v), f"{v}.png") for v in set(vit[:4])]
            txt = f"+{len(vit)} no {vit[0]}" if len(set(vit)) == 1 else f"+{len(vit)} kills"
            linhas.append(f'<div class="linha"><div class="tag">KILLS</div>{ics} {txt}</div>')
        mortes = [e for e in riot.get("mortes", []) if t0 < e["t"] <= t1]
        if mortes:
            linhas.append(f'<div class="linha"><div class="tag">MORTES</div>+{len(mortes)}</div>')
        novos = []  # itens a sério (≥ 900 de ouro), sem consumíveis, sentinelas nem componentes baratos
        for c in riot.get("compras", []):
            it = itens.get(str(c["item"]), {})
            if (c["tipo"] == "ITEM_PURCHASED" and t0 < c["t"] <= t1 and it.get("gold", {}).get("total", 0) >= 900
                    and not {"Consumable", "Trinket"} & set(it.get("tags", [])) and c["item"] not in novos):
                novos.append(c["item"])
        if novos:
            ics = "".join(f'<div class="ic"><img src="item_{i}.png" /></div>' for i in novos[:3])
            ficheiros += [(icone_item(i), f"item_{i}.png") for i in novos[:3]]
            nomes = " + ".join(itens[str(i)]["name"] for i in novos[:2])
            txt = nomes if len(novos) <= 2 and len(nomes) <= 28 else (
                itens[str(novos[0])]["name"] if len(novos) == 1 else f"{len(novos)} itens novos")
            linhas.append(f'<div class="linha"><div class="tag">ITENS</div>{ics} {txt}</div>')
    minutos = max(1, round((t1 - t0) / 60))
    tem_card = card and bool(linhas)
    campos = {"campeao": campeao, "relogio_de": mmss(t0), "relogio_ate": mmss(t1), "salto": f"{minutos} MIN DEPOIS",
              "linhas": "\n    ".join(linhas), "curto": "true" if curto else "false", "tem_card": "true" if tem_card else "false"}
    pasta = _montar(pasta_kit / f"trans_{int(t0)}_{int(t1)}", "transicao.html", campos, tema(campeao), ficheiros)
    if curto:
        return pasta, CORTE_CURTA, DUR_CURTA
    return pasta, CORTE_COMPLETA, DUR_COMPLETA if tem_card else 1.95


def titulo(pasta_kit, nome, texto, campeao, largura=1920, altura=1080, y=None, kicker="", sub="", dur=3.5, segura=False,
           fonte_max=None):
    """Título minimalista (titulo.html): 1.ª linha clara, seguintes no dourado do tema. segura=True → animação de
    1,3 s e o editar.py congela o último frame (texto fixo do topo do Short). Tamanho da letra pela linha mais
    comprida (Cinzel 900 em maiúsculas ≈ 0,72 em por letra, medido a 03/11). Devolve (pasta, y onde o texto acaba)."""
    linhas = [l for l in texto.upper().split("\n") if l.strip()]
    util = largura * 0.86
    fonte = int(min(fonte_max or (118 if largura > 1500 else 96), util / (max(len(l) for l in linhas) * 0.72)))
    veu_h = int(fonte * 1.12 * len(linhas) + 150 + (60 if sub else 0))
    y = (altura - veu_h) // 2 if y is None else y
    campos = {"largura": str(largura), "altura": str(altura), "y": str(y), "veu_w": str(int(largura * 0.98)),
              "veu_h": str(veu_h), "fonte": str(fonte), "kicker": kicker.upper(), "kicker_px": str(max(20, fonte // 4)),
              "sub_px": str(max(24, fonte // 3)), "fio_w": str(int(min(util, largura * 0.5))),
              "linhas": "\n    ".join(f'<div class="linha-txt{" ouro" if k else ""}">{l}</div>' for k, l in enumerate(linhas)),
              "sub": f'<div class="sub">{sub}</div>' if sub else "", "dur": f"{dur:.2f}",
              "segura": "true" if segura else "false"}
    return _montar(pasta_kit / f"titulo_{nome}", "titulo.html", campos, tema(campeao), []), y + veu_h - 50


def compras_limpas(riot):
    """Compras da Riot sem as desfeitas na loja (ITEM_UNDO anula a última compra desse item)."""
    feitas = []
    for c in riot.get("compras", []):
        if c["tipo"] == "ITEM_UNDO":
            for k in range(len(feitas) - 1, -1, -1):
                if feitas[k]["item"] == c["item"]:
                    del feitas[k]
                    break
        elif c["tipo"] == "ITEM_PURCHASED":
            feitas.append(c)
    return feitas


def base(pasta_kit, riot, grandes, t_ini, t_fim, t_compra):
    """Ida à base: compras entre os segundos de jogo t_ini–t_fim; o relógio do card é o segundo da compra do item grande
    (t_compra). 1.º item grande em destaque, o resto da compra em pequeno.
    Sem "ouro gasto": o preço de tabela conta outra vez os componentes que ele já tinha (o número sairia errado)."""
    campeao = riot["campeao"]
    itens, _, icone_item = _ddragon()
    compra = [c["item"] for c in compras_limpas(riot) if t_ini - 0.5 <= c["t"] <= t_fim + 0.5]
    principal = grandes[0]
    outros = []
    for i in compra:  # o resto que se vê: itens a sério (≥ 300), sem consumíveis nem sentinelas, sem repetir
        it = itens.get(str(i), {})
        if (i != principal and i not in outros and it.get("gold", {}).get("total", 0) >= 300
                and not {"Consumable", "Trinket"} & set(it.get("tags", []))):
            outros.append(i)
    ficheiros = [(icone_item(principal), f"item_{principal}.png")] + [(icone_item(i), f"item_{i}.png") for i in outros[:5]]
    resto = ""
    if outros:
        resto = '<div class="tag">+</div>' + "".join(f'<div class="mini"><img src="item_{i}.png" /></div>' for i in outros[:5])
    it = itens[str(principal)]
    campos = {"relogio": mmss(t_compra), "item": str(principal), "nome": it["name"].upper(),
              "rotulo": "NOVAS BOTAS" if "Boots" in it.get("tags", []) else "NOVO ITEM",
              "resto": resto, "ouro_txt": ""}
    return _montar(pasta_kit / f"base_{int(t_ini)}", "base.html", campos, tema(campeao), ficheiros)


def _render_um(pasta):
    """index.html → card.webm (fundo transparente). Cache pelo conteúdo do HTML."""
    marca = hashlib.sha1((pasta / "index.html").read_bytes()).hexdigest()
    webm, feito = pasta / "card.webm", pasta / "card.sha1"
    if webm.exists() and feito.exists() and feito.read_text() == marca:
        return webm
    env = dict(os.environ, PATH=f"{NODE};{os.environ.get('PATH', '')}", HYPERFRAMES_TELEMETRY="0", DO_NOT_TRACK="1")
    r = subprocess.run([str(HF), "render", "--format", "webm", "-o", "card.webm"], cwd=pasta, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 or not webm.exists():
        raise RuntimeError(f"HyperFrames falhou em {pasta.name}:\n{(r.stdout + r.stderr)[-1500:]}")
    feito.write_text(marca)
    return webm


def renderizar(pastas, paralelo=3):
    """Várias composições ao mesmo tempo (cada uma usa um Chrome sem janela)."""
    with ThreadPoolExecutor(paralelo) as ex:
        return list(ex.map(_render_um, pastas))


def whoosh(destino):
    """Sopro curto por baixo da transição (ruído rosa filtrado, gerado aqui — sem direitos)."""
    if not destino.exists():
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-t", "0.8", "-i",
                        "anoisesrc=c=pink:r=48000:a=0.5", "-af",
                        "highpass=f=300,lowpass=f=3500,afade=t=in:d=0.4,afade=t=out:st=0.4:d=0.4,volume=0.5",
                        "-ac", "2", str(destino)], check=True)
    return destino


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    trab = PASTA / "trabalho" / sys.argv[1]
    riot = json.loads((trab / "riot.json").read_text(encoding="utf-8"))
    pastas = [multikill(trab / "kit", riot, e["t"], e["multikill"], f"{riot['campeao']} ADC")
              for e in riot.get("kills", []) if e.get("especial") == "KILL_MULTI"]
    for w in renderizar(pastas):
        print(w)
