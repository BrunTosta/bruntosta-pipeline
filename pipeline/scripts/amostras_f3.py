"""F3 (14/11) — 3 cards de item + 3 gráficos de amostra, com DADOS REAIS de uma partida já validada. NÃO integra nada ao pipeline.
Partida: gravação 2026-11-10_23-42-43, partida 1 (Veigar 13/10/14, vitória, 45,8 min; pior momento de ouro -2,3K aos 24:00 e fim +5,5K).
Item dos cards: Chama Sombria (comprada aos ~26:14 do jogo; receita = Alternador Hextec + Bastão Desnecessariamente Grande, do Data Dragon).
Fundo de revisão: 5 s REAIS da gravação logo depois da compra (trabalho\\amostras_f3\\base\\clip_base.mp4, cortado antes).
Gera, em trabalho\\amostras_f3\\<nome>\\, uma composição HyperFrames (modelos em recursos\\kit\\modelos_f3\\) e renderiza com o kit_hf
(WebM com transparência). Depois sobrepõe no clipe de fundo → saida\\amostras_f3\\*.mp4 + um quadro .png de cada.
Uso: .venv\\Scripts\\python.exe scripts\\amostras_f3.py [nome ...]     (nomes: forja ficha manchete curva duelo codigo; sem nome = todos)
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_hf  # noqa: E402

PASTA = Path(__file__).resolve().parent.parent
PROJ = PASTA / "trabalho" / "2026-11-10_23-42-43"
BASE = PASTA / "trabalho" / "amostras_f3"
SAIDA = PASTA / "saida" / "amostras_f3"
MODELOS = PASTA / "recursos" / "kit" / "modelos_f3"
CLIPE = BASE / "base" / "clip_base.mp4"
ITEM = "4645"            # Chama Sombria
FONTE = PASTA / "assets" / "fonts" / "Anton-Regular.ttf"
UM, MENOS = "+", "-"


def kfmt(v):
    return f"{UM if v >= 0 else MENOS}{abs(v) / 1000:.1f}K".replace(".", ",")


def mil(v):
    return f"{v / 1000:.1f}K".replace(".", ",")


def stats_numericos(desc):
    """[(valor, nome, é_percentual)] na ordem do bloco <stats> do Data Dragon."""
    m = re.search(r"<stats>(.*?)</stats>", desc, re.S)
    saida = []
    for linha in re.split(r"<br\s*/?>", m.group(1) if m else ""):
        n = re.search(r"<attention>\s*([\d.,]+)\s*</attention>\s*(%?)\s*(?:de\s+)?(.*)", linha, re.S)
        if n:
            nome = re.sub(r"<[^>]+>", "", n.group(3)).strip()
            saida.append((int(float(n.group(1).replace(",", "."))), nome, n.group(2) == "%"))
    return saida


def dados():
    riot = json.loads((PROJ / "riot_j1.json").read_text(encoding="utf-8"))
    extra = json.loads((PROJ / "riot_extra_j1.json").read_text(encoding="utf-8"))
    itens = json.loads(next(p for p in sorted((PASTA / "recursos" / "ddragon").iterdir(), reverse=True)
                            if (p / "item.json").exists()).joinpath("item.json").read_text(encoding="utf-8"))["data"]
    et = json.loads((PASTA / "config" / "etiquetas_itens.json").read_text(encoding="utf-8"))["itens"]
    compra = next(c for c in kit_hf.compras_limpas(riot) if str(c["item"]) == ITEM)
    it = itens[ITEM]
    comp = [str(x) for x in it["from"]]
    final_ids = [str(i) for i in riot["itens_finais"] if str(i) in itens]
    ap_total = sum(v for i in final_ids for v, n, pct in stats_numericos(itens[i]["description"]) if n.startswith("Poder de Habilidade"))
    ap_item = next(v for v, n, pct in stats_numericos(it["description"]) if n.startswith("Poder de Habilidade"))
    passiva = re.search(r"<passive>(.*?)</passive>", it["description"], re.S)
    minuto = int(compra["t"] // 60)
    ouro_min = next(o for o in extra["ouro_por_min"] if o["min"] >= minuto)  # ponto do minuto da compra
    return {"riot": riot, "extra": extra, "itens": itens, "it": it, "comp": comp, "etiqueta": et[ITEM]["etiqueta"],
            "relogio": kit_hf.mmss(compra["t"]), "t_compra": compra["t"], "ap_item": ap_item, "ap_total": ap_total,
            "passiva": re.sub(r"<[^>]+>", "", passiva.group(1)).strip() if passiva else "",
            "ouro_min": ouro_min, "stats": stats_numericos(it["description"])}


def montar(nome, modelo, campos, fichas_icone):
    pasta = BASE / nome
    pasta.mkdir(parents=True, exist_ok=True)
    html = (MODELOS / modelo).read_text(encoding="utf-8")
    t = kit_hf.tema("Veigar")
    for k, v in t.items():
        html = html.replace(f"__{k}__", json.dumps(v) if isinstance(v, (list, bool)) else str(v))
    for k in sorted(campos, key=len, reverse=True):
        html = html.replace(f"__{k}__", str(campos[k]))
    sobra = re.findall(r"__[A-Za-z0-9_]+__", html)
    if sobra:
        raise SystemExit(f"{nome}: placeholders sem valor: {sorted(set(sobra))}")
    (pasta / "index.html").write_text(html, encoding="utf-8")
    shutil.copy(kit_hf.KIT / "gsap.min.js", pasta / "gsap.min.js")
    shutil.copy(FONTE, pasta / "Anton-Regular.ttf")
    for origem, dest in fichas_icone:
        shutil.copy(origem, pasta / dest)
    return pasta


# ------------------------------------------------------------------ cards
def cartao_forja(d, icone):
    nome = d["it"]["name"].upper()
    c1, c2 = d["comp"][:2]
    return montar("forja", "forja.html", {
        "KICKER": "ITEM COMPLETO", "RELOGIO": d["relogio"], "ITEM_ID": ITEM, "NOME": nome, "ETIQUETA": d["etiqueta"],
        "C1_ID": c1, "C2_ID": c2, "C1_NOME": d["itens"][c1]["name"], "C2_NOME": d["itens"][c2]["name"]},
        [(icone(i), f"item_{i}.png") for i in [ITEM, c1, c2]])


def cartao_ficha(d, icone):
    linhas = []
    for valor, nome, pct in d["stats"]:
        e_ap = nome.startswith("Poder de Habilidade")
        barra = nota = ""
        if e_ap:
            p = round(100 * d["ap_item"] / d["ap_total"], 1)
            barra = f'<div class="barra"><i style="--p:{p}%"></i></div>'
            nota = f'<div class="nota">{round(p)}% do AP bruto dos itens da build final (sem runas nem passivas)</div>'
        passos = [round(valor * (1 - (1 - k / 8) ** 3)) for k in range(9)]      # 0 -> valor real, desaceleração suave
        spans = "".join(f"<span>{v}</span>" for v in passos)
        linhas.append(f'<div class="linha"><div class="r-nome">{nome}</div>'
                      f'<div class="r-valor mais{" pct" if pct else ""}">{spans}</div>{barra}{nota}</div>')
    return montar("ficha", "ficha.html", {
        "KICKER": "ITEM COMPLETO", "RELOGIO": d["relogio"], "ITEM_ID": ITEM, "NOME": d["it"]["name"].upper(),
        "PASSIVA": d["passiva"].upper(), "LINHAS": "".join(linhas)}, [(icone(ITEM), f"item_{ITEM}.png")])


def cartao_manchete(d, icone):
    nome = d["it"]["name"].upper()
    letras = "".join(f"<span>{c if c != ' ' else '&nbsp;'}</span>" for c in nome)
    v = d["ouro_min"]["diff"]
    return montar("manchete", "manchete.html", {
        "KICKER": "ITEM COMPLETO", "RELOGIO": d["relogio"], "ITEM_ID": ITEM, "NOME": nome, "LETRAS": letras,
        "ETIQUETA": d["etiqueta"], "OURO_TXT": kfmt(v), "SINAL_CLASSE": "pos" if v >= 0 else "neg"},
        [(icone(ITEM), f"item_{ITEM}.png")])


# ------------------------------------------------------------------ gráficos
def grafico_curva(d, icone):
    pts = d["extra"]["ouro_por_min"]
    W, H, T0, D = 960, 260, 0.6, 2.5
    maxmin = pts[-1]["min"]
    hi = (max(p["diff"] for p in pts) // 1000 + 1) * 1000
    lo = (min(p["diff"] for p in pts) // 1000 - 1) * 1000
    X = lambda m: round(m / maxmin * W, 1)
    Y = lambda v: round((hi - v) / (hi - lo) * H, 1)
    y0 = Y(0)
    linha = "M" + " L".join(f"{X(p['min'])},{Y(p['diff'])}" for p in pts)
    area = linha + f" L{X(maxmin)},{y0} L0,{y0} Z"
    pior, fim = d["extra"]["pior_momento"], d["extra"]["final"]
    leituras = "".join(
        f'<div class="lv"><em>{kit_hf.mmss(p["min"] * 60)}</em><b class="{"pos" if p["diff"] >= 0 else "neg"}">{kfmt(p["diff"])}</b></div>' for p in pts)
    tempos = [round(T0 + X(p["min"]) / W * D, 3) for p in pts]
    eixos = "".join(f'<div class="eixo" style="left:{X(m) - 14}px;top:{H + 8}px">{m}\'</div>' for m in range(0, int(maxmin) + 1, 10))
    for v in sorted({0, hi, lo}):
        eixos += f'<div class="eixo" style="left:-62px;top:{Y(v) - 10}px;width:52px;text-align:right">{"0" if v == 0 else f"{v / 1000:+.0f}K"}</div>'
    px_p, py_p, px_f, py_f = X(pior["min"]), Y(pior["diff"]), X(fim["min"]), Y(fim["diff"])
    return montar("curva", "g_curva.html", {
        "SUB": f"{d['riot']['campeao']} · cada ponto é um minuto (Riot)", "LEITURAS": leituras, "Y0": y0, "AREA": area, "LINHA": linha,
        "EIXOS": eixos, "TEMPOS": json.dumps(tempos), "T_PIOR": round(T0 + px_p / W * D, 3),
        "PX_PIOR": px_p, "PY_PIOR": py_p, "PX_FIM": px_f, "PY_FIM": py_f,
        "LX_PIOR": px_p - 262, "LY_PIOR": min(py_p - 30, H - 60), "LX_FIM": px_f - 215, "LY_FIM": max(py_f - 74, -40),
        "CLK_PIOR": kit_hf.mmss(pior["min"] * 60), "V_PIOR": kfmt(pior["diff"]),
        "CLK_FIM": kit_hf.mmss(fim["min"] * 60), "V_FIM": kfmt(fim["diff"])}, [])


def kills_em(extra, t):
    ult = [p for p in extra["placar_kills"] if p["t"] <= t]
    return (ult[-1]["meu_time"], ult[-1]["inimigo"]) if ult else (0, 0)


def grafico_duelo(d, icone):
    pts = d["extra"]["ouro_por_min"]
    a, b = d["extra"]["pior_momento"], d["extra"]["final"]
    ka, kb = kills_em(d["extra"], a["min"] * 60), kills_em(d["extra"], b["min"] * 60)
    gmax = max(a["meu_time"], a["inimigo"], b["meu_time"], b["inimigo"]) * 1.05
    kmax = max(*ka, *kb) * 1.05

    def linha(rot, va, vb, escala, fmt):
        def barra(cls, tag, x, y):
            return (f'<div class="b {cls}"><i data-a="{round(100 * x / escala, 1)}" data-b="{round(100 * y / escala, 1)}"></i><span class="tag">{tag}</span>'
                    f'<span class="va">{fmt(x)}</span><span class="vb">{fmt(y)}</span></div>')
        return (f'<div class="row"><div class="rl">{rot}</div>' + barra("me", "MEU TIME", va[0], vb[0]) + barra("en", "INIMIGO", va[1], vb[1]) + "</div>")
    linhas = (linha("OURO TOTAL", (a["meu_time"], a["inimigo"]), (b["meu_time"], b["inimigo"]), gmax, mil)
              + linha("KILLS", ka, kb, kmax, str))
    return montar("duelo", "g_duelo.html", {
        "KICKER": "PIOR MOMENTO → FIM", "CLK_A": kit_hf.mmss(a["min"] * 60), "CLK_B": kit_hf.mmss(b["min"] * 60), "LINHAS": linhas,
        "OURO_A": kfmt(a["diff"]), "OURO_B": kfmt(b["diff"])}, [])


def grafico_codigo(d, icone):
    pts = d["extra"]["ouro_por_min"]
    ex = d["extra"]
    N, W, T0, D = 46, 1480, 0.65, 2.5
    por_min = {int(p["min"]): p["diff"] for p in pts}            # 1 ponto por minuto cheio (0..45)
    cel, leit, tempos = "", "", []
    for k in range(N):
        v = por_min.get(k, pts[-1]["diff"])
        t = min(1.0, abs(v) / 6000)
        c0, c1 = (42, 33, 64), ((255, 77, 94) if v < 0 else (56, 240, 208))
        cor = "rgb(%d,%d,%d)" % tuple(round(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))
        cel += f'<div style="background:{cor}"></div>'
        km, ki = kills_em(ex, k * 60)
        leit += (f'<div class="lv"><em>{kit_hf.mmss(k * 60)}</em><b class="{"pos" if v >= 0 else "neg"}">{kfmt(v)}</b>'
                 f'<u>KILLS {km} × {ki}</u></div>')
        tempos.append(round(T0 + k / N * D, 3))
    maxk = max(ex["placar_kills"][-1]["meu_time"], ex["placar_kills"][-1]["inimigo"])
    def caminho(chave):
        return "M0,92 " + " ".join(f"L{round(p['t'] / 60 / N * W, 1)},{round(92 - p[chave] / maxk * 86, 1)}" for p in ex["placar_kills"])
    eixos = "".join(f'<div class="eixo" style="left:{round(m / N * W)}px">{m}\'</div>' for m in range(0, N, 10))
    leg = ('LINHAS (kills)<i style="background:#FFD84A"></i>meu time<i style="background:#ff8fd0"></i>inimigo'
           '&nbsp;&nbsp;&nbsp;&nbsp;CÉLULAS (ouro, 1 = minuto)<i style="background:#ff4d5e"></i>atrás<i style="background:#38f0d0"></i>à frente')
    return montar("codigo", "g_codigo.html", {
        "LEGENDA": leg, "LEITURAS": leit, "KILLS_MEU": caminho("meu_time"), "KILLS_INIMIGO": caminho("inimigo"),
        "CELULAS": cel, "EIXOS": eixos, "TEMPOS": json.dumps(tempos)}, [])


FABRICAS = {"forja": cartao_forja, "ficha": cartao_ficha, "manchete": cartao_manchete,
            "curva": grafico_curva, "duelo": grafico_duelo, "codigo": grafico_codigo}
NOMES_SAIDA = {"forja": "cartao_A_forja", "ficha": "cartao_B_ficha", "manchete": "cartao_C_manchete",
               "curva": "grafico_A_curva", "duelo": "grafico_B_duelo", "codigo": "grafico_C_codigo"}
QUADRO_S = {"forja": 2.3, "ficha": 2.6, "manchete": 1.9, "curva": 3.2, "duelo": 3.3, "codigo": 3.2}   # segundo do quadro-estático


def sobrepor(nome, webm):
    SAIDA.mkdir(parents=True, exist_ok=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(webm)],
                               capture_output=True, text=True).stdout.strip())
    destino = SAIDA / f"{NOMES_SAIDA[nome]}.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(CLIPE), "-c:v", "libvpx-vp9", "-i", str(webm),
                    "-filter_complex", "[0:v][1:v]overlay=0:0:eof_action=pass:format=auto,format=yuv420p[v]",
                    "-map", "[v]", "-map", "0:a:0", "-t", f"{min(dur, 4.2):.2f}", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                    "-c:a", "aac", "-b:a", "160k", str(destino)], check=True)
    png = SAIDA / f"{NOMES_SAIDA[nome]}.png"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(QUADRO_S[nome]), "-i", str(destino), "-frames:v", "1", str(png)], check=True)
    return destino, png


def main(nomes):
    if not kit_hf.disponivel():
        raise SystemExit("Node/HyperFrames indisponíveis (kit_hf.disponivel() = False).")
    d = dados()
    _, _, icone_item = kit_hf._ddragon()
    pastas = {n: FABRICAS[n](d, icone_item) for n in nomes}
    for n, p in pastas.items():
        print("render", n, flush=True)
        webm = kit_hf._render_um(p)
        mp4, png = sobrepor(n, webm)
        print("  ->", mp4.name, png.name, flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main([a for a in sys.argv[1:] if a in FABRICAS] or list(FABRICAS))
