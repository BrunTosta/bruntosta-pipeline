"""F4 (14/11) — versões compactas, 16:9 e 9:16, dos overlays escolhidos pelo Bruno: card MANCHETE (recorrente), card FORJA (especial),
gráfico CURVA (narrativo) e gráfico DUELO (comparação). Só TESTES CURTOS; módulos DESATIVADOS por padrão (config\\overlays_f4.json: ligado=false);
nada é integrado ao pipeline principal, nenhum vídeo completo é renderizado.

Correções pedidas: (1) nada sobre loja, tooltips, webcam, HUD, chat ou minimapa (config\\zonas_seguras.json + teste automático da caixa de alfa de
cada render); (2) versões 9:16 próprias, na zona livre do Short; (3) menos texto; (4) tempos de leitura confortáveis; (5) som sintetizado (scripts\\sfx_f4.py).
Dados REAIS: partida 1 de 10/11 (ver scripts\\amostras_f3.py). Fundos de revisão: 6 s reais da gravação (16:9 com a loja ABERTA, o pior caso; 9:16 montado
no layout 62/38 dos Shorts).
Uso: .venv\\Scripts\\python.exe scripts\\amostras_f4.py --teste [manchete forja curva duelo] [--so16 | --so9]
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import amostras_f3 as f3  # noqa: E402  (dados reais e formatadores; não alterado)
import kit_hf  # noqa: E402
import sfx_f4  # noqa: E402

PASTA = Path(__file__).resolve().parent.parent
BASE = PASTA / "trabalho" / "amostras_f4"
SAIDA = PASTA / "saida" / "amostras_f4"
MODELOS = PASTA / "recursos" / "kit" / "modelos_f4"
CFG = PASTA / "config" / "overlays_f4.json"
ZONAS = json.loads((PASTA / "config" / "zonas_seguras.json").read_text(encoding="utf-8"))
GRAVACAO = PASTA / "entrada" / "2026-11-10 23-42-43.mp4"
CLIPE_16 = BASE / "fundo" / "clip16.mp4"
CLIPE_9 = BASE / "fundo" / "clip9.mp4"
CLIPE_S = 6.0

# formato -> (canvas, {design: (gx, gy, escala)}); a escala converte as 860 unidades-base do desenho em pixels
FORMATOS = {
    "16x9": ((1920, 1080), {"manchete": (20, 90, 0.5), "forja": (20, 70, 0.5), "curva": (20, 90, 0.5), "duelo": (20, 90, 0.5)}),
    "9x16": ((1080, 1920), {"manchete": (60, 175, 1.0), "forja": (174, 150, 0.85), "curva": (230, 150, 0.72), "duelo": (248, 150, 0.68)}),
}
DURACAO = {"manchete": 2.8, "forja": 4.0, "curva": 5.2, "duelo": 5.2}
QUADRO_S = {"manchete": 1.7, "forja": 3.1, "curva": 4.4, "duelo": 4.4}      # quadro estático (leitura final)


def ligado():
    """Módulos F4 ligados no pipeline? Padrão: NÃO (config\\overlays_f4.json)."""
    try:
        return bool(json.loads(CFG.read_text(encoding="utf-8")).get("ligado", False))
    except (OSError, ValueError):
        return False


def volume_sfx():
    return float(json.loads(CFG.read_text(encoding="utf-8")).get("som", {}).get("volume_sfx", 0.55))


# ------------------------------------------------------------------ utilidades de texto
def quebrar_nome(nome, limite=15):
    """'CHAMA SOMBRIA' -> ['CHAMA SOMBRIA']; nomes longos em 2 linhas equilibradas."""
    if len(nome) <= limite or " " not in nome:
        return [nome]
    palavras, melhor = nome.split(), None
    for i in range(1, len(palavras)):
        a, b = " ".join(palavras[:i]), " ".join(palavras[i:])
        if melhor is None or abs(len(a) - len(b)) < abs(len(melhor[0]) - len(melhor[1])):
            melhor = (a, b)
    return list(melhor)


def fonte_para(linhas, largura, teto):
    return int(min(teto, largura / (0.46 * max(len(x) for x in linhas))))


def letras(linhas):
    return "<br>".join("".join(f"<span>{c if c != ' ' else '&nbsp;'}</span>" for c in l) for l in linhas)


# ------------------------------------------------------------------ montagem
def montar(nome, modelo, fmt, desenho, campos, icones):
    (W, H), pos = FORMATOS[fmt]
    gx, gy, esc = pos[desenho]
    pasta = BASE / f"{nome}_{fmt}"
    pasta.mkdir(parents=True, exist_ok=True)
    html = (MODELOS / modelo).read_text(encoding="utf-8")
    t = kit_hf.tema("Veigar")
    for k, v in t.items():
        html = html.replace(f"__{k}__", json.dumps(v) if isinstance(v, (list, bool)) else str(v))
    campos = dict(campos, W=W, H=H, GX=gx, GY=gy, ESC=esc)
    for k in sorted(campos, key=len, reverse=True):
        html = html.replace(f"__{k}__", str(campos[k]))
    sobra = re.findall(r"__[A-Za-z0-9_]+__", html)
    if sobra:
        raise SystemExit(f"{nome}_{fmt}: placeholders sem valor: {sorted(set(sobra))}")
    (pasta / "index.html").write_text(html, encoding="utf-8")
    shutil.copy(kit_hf.KIT / "gsap.min.js", pasta / "gsap.min.js")
    shutil.copy(f3.FONTE, pasta / "Anton-Regular.ttf")
    for origem, dest in icones:
        shutil.copy(origem, pasta / dest)
    return pasta


def d_manchete(d, icone, fmt):
    linhas = quebrar_nome(d["it"]["name"].upper())
    fs = fonte_para(linhas, 540, 104)
    eq_top = round(44 + len(linhas) * fs * 1.02 + 12)
    ev = [("whoosh", 0.05), ("pop", 0.35), ("tick", 0.55), ("brilho", 1.0), ("whoosh", 2.45)]
    return montar("manchete", "manchete.html", fmt, "manchete", {
        "ITEM_ID": f3.ITEM, "LETRAS": letras(linhas), "FS": fs, "EQ_TOP": eq_top, "ETIQUETA": d["etiqueta"]},
        [(icone(f3.ITEM), f"item_{f3.ITEM}.png")]), ev


def d_forja(d, icone, fmt):
    nome = d["it"]["name"].upper()
    linhas = quebrar_nome(nome)
    fs = fonte_para(linhas, 760, 140)
    c1, c2 = d["comp"][:2]
    ev = [("whoosh", 0.05), ("pop", 0.15), ("pop", 0.3), ("pop", 0.6), ("sobe", 1.58), ("impacto", 1.6), ("brilho", 1.66),
          ("pop", 2.35), ("whoosh", 3.55)]
    return montar("forja", "forja.html", fmt, "forja", {
        "ITEM_ID": f3.ITEM, "C1_ID": c1, "C2_ID": c2, "NOME": "<br>".join(linhas), "FS": fs,
        "PILULA_TOP": round(480 + len(linhas) * fs * 1.02 + 34), "ETIQUETA": d["etiqueta"]},
        [(icone(i), f"item_{i}.png") for i in (f3.ITEM, c1, c2)]), ev


def d_curva(d, icone, fmt):
    pts = d["extra"]["ouro_por_min"]
    W, H, T0, D = 780, 400, 0.65, 2.8
    maxmin = pts[-1]["min"]
    hi = (max(p["diff"] for p in pts) // 1000 + 1) * 1000
    lo = (min(p["diff"] for p in pts) // 1000 - 1) * 1000
    X = lambda m: round(m / maxmin * W, 1)
    Y = lambda v: round((hi - v) / (hi - lo) * H, 1)
    y0 = Y(0)
    linha = "M" + " L".join(f"{X(p['min'])},{Y(p['diff'])}" for p in pts)
    area = linha + f" L{X(maxmin)},{y0} L0,{y0} Z"
    pior, fim = d["extra"]["pior_momento"], d["extra"]["final"]
    leituras = "".join(f'<div class="lv"><em>{kit_hf.mmss(p["min"] * 60)}</em><b class="{"pos" if p["diff"] >= 0 else "neg"}">{f3.kfmt(p["diff"])}</b></div>'
                       for p in pts)
    tempos = [round(T0 + X(p["min"]) / W * D, 3) for p in pts]
    px_p, py_p, px_f, py_f = X(pior["min"]), Y(pior["diff"]), X(fim["min"]), Y(fim["diff"])
    t_pior = round(T0 + px_p / W * D, 3)
    ev = [("whoosh", 0.05), ("whoosh", T0), ("pop", t_pior), ("pop", T0 + D - 0.05), ("brilho", T0 + D), ("whoosh", 4.8)]
    return montar("curva", "curva.html", fmt, "curva", {
        "LEITURAS": leituras, "Y0": y0, "AREA": area, "LINHA": linha, "TEMPOS": json.dumps(tempos), "T_PIOR": t_pior,
        "PX_PIOR": px_p, "PY_PIOR": py_p, "PX_FIM": px_f, "PY_FIM": py_f,
        "LX_PIOR": max(0, px_p - 250), "LY_PIOR": min(py_p - 44, H - 100), "LX_FIM": px_f - 235, "LY_FIM": max(py_f - 120, -70),
        "V_PIOR": f3.kfmt(pior["diff"]), "V_FIM": f3.kfmt(fim["diff"])}, []), ev


def d_duelo(d, icone, fmt):
    a, b = d["extra"]["pior_momento"], d["extra"]["final"]
    ka, kb = f3.kills_em(d["extra"], a["min"] * 60), f3.kills_em(d["extra"], b["min"] * 60)
    gmax, kmax = max(a["meu_time"], a["inimigo"], b["meu_time"], b["inimigo"]) * 1.05, max(*ka, *kb) * 1.05

    def linha(rot, va, vb, escala, fmtv):
        def barra(cls, tag, x, y):
            return (f'<div class="b {cls}"><i data-a="{round(100 * x / escala, 1)}" data-b="{round(100 * y / escala, 1)}"></i><span class="tag">{tag}</span>'
                    f'<span class="va">{fmtv(x)}</span><span class="vb">{fmtv(y)}</span></div>')
        return f'<div class="row"><div class="rl">{rot}</div>' + barra("me", "TIME", va[0], vb[0]) + barra("en", "INIMIGO", va[1], vb[1]) + "</div>"
    linhas = (linha("OURO", (a["meu_time"], a["inimigo"]), (b["meu_time"], b["inimigo"]), gmax, f3.mil)
              + linha("KILLS", ka, kb, kmax, str))
    ev = [("whoosh", 0.05), ("pop", 0.6), ("pop", 1.0), ("whoosh", 2.2), ("pop", 2.65), ("pop", 2.75), ("brilho", 3.3), ("whoosh", 4.8)]
    return montar("duelo", "duelo.html", fmt, "duelo", {
        "CLK_A": kit_hf.mmss(a["min"] * 60), "CLK_B": kit_hf.mmss(b["min"] * 60), "LINHAS": linhas,
        "OURO_A": f3.kfmt(a["diff"]), "OURO_B": f3.kfmt(b["diff"])}, []), ev


DESENHOS = {"manchete": d_manchete, "forja": d_forja, "curva": d_curva, "duelo": d_duelo}


# ------------------------------------------------------------------ momentos importantes
def eventos_importantes(riot):
    """Segundos de JOGO de kills, mortes, assistências, estruturas e monstros épicos (Riot). Overlay nenhum deve cair em cima disto."""
    ev = [e["t"] for chave in ("kills", "mortes", "assists", "estruturas", "monstros") for e in riot.get(chave, []) if "t" in e]
    return sorted(ev)


def janela_livre(riot, t_jogo_ini, dur, margem=4.0):
    """Eventos importantes que caem em [ini - margem, ini + dur + margem] (vazio = a janela está livre)."""
    return [round(t, 1) for t in eventos_importantes(riot) if t_jogo_ini - margem <= t <= t_jogo_ini + dur + margem]


def achar_janela_calma(riot, dur=CLIPE_S, margem=8.0, de=600, ate=1500):
    """Primeiro instante de jogo, entre 'de' e 'ate' s, com margem livre de eventos importantes."""
    ev = eventos_importantes(riot)
    t = de
    while t < ate:
        if not any(t - margem <= e <= t + dur + margem for e in ev):
            return float(t)
        t += 5
    raise SystemExit("Nenhuma janela calma encontrada.")


# ------------------------------------------------------------------ fundos reais de revisão
def preparar_fundos():
    (BASE / "fundo").mkdir(parents=True, exist_ok=True)
    if not CLIPE_16.exists():   # 16:9: logo depois da compra, com a loja aberta (pior caso para sobreposição)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", "1862", "-i", str(GRAVACAO), "-t", str(CLIPE_S),
                        "-map", "0:v:0", "-map", "0:a:0", "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "160k", str(CLIPE_16)], check=True)
    if not CLIPE_9.exists():    # 9:16: layout 62/38 dos Shorts (jogo 1080x1190 em cima, webcam 1080x730 embaixo), numa luta real
        riot = json.loads((f3.PROJ / "riot_j1.json").read_text(encoding="utf-8"))
        import short_v2
        off = short_v2.offset_riot(f3.PROJ, riot)
        t = off + achar_janela_calma(riot)      # momento CALMO: nenhum overlay cai em cima de kill, morte ou objetivo
        filtro = ("[0:v]crop=980:1080:470:0,scale=1080:1190,setsar=1[g];"
                  "[0:v]crop=385:218:1255:862,scale=-2:730,crop=1080:730,setsar=1[w];[g][w]vstack=inputs=2,fps=60[v]")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(GRAVACAO), "-t", str(CLIPE_S),
                        "-filter_complex", filtro, "-map", "[v]", "-map", "0:a:0", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", str(CLIPE_9)], check=True)


# ------------------------------------------------------------------ teste de zonas
def caixa_alfa(webm, canvas):
    """União, em todos os quadros, da área com alfa > 20 -> (x0, y0, x1, y1) em pixels do canvas."""
    W, H = canvas
    w, h = W // 4, H // 4
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-c:v", "libvpx-vp9", "-i", str(webm),
                        "-vf", f"fps=8,alphaextract,scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True)
    quadros = np.frombuffer(r.stdout, dtype=np.uint8).reshape(-1, h, w)
    m = quadros.max(axis=0) > 70   # brilhos muito fracos (borda do glow) não contam
    ys, xs = np.where(m)
    if not len(xs):
        return None
    return (int(xs.min()) * 4, int(ys.min()) * 4, int(xs.max() + 1) * 4, int(ys.max() + 1) * 4)


def cruza(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def checar_zonas(caixa, fmt):
    """Lista das zonas proibidas que a caixa toca (vazia = passou) e se está dentro da zona livre."""
    z = ZONAS[fmt]
    toca = [nome for nome, r in z["proibidas"].items() if cruza(caixa, r)]
    l = z["livre"]
    dentro = caixa[0] >= l[0] - 24 and caixa[1] >= l[1] - 24 and caixa[2] <= l[2] + 24 and caixa[3] <= l[3] + 24
    return toca, dentro


# ------------------------------------------------------------------ saída
def sobrepor(desenho, fmt, webm, eventos):
    SAIDA.mkdir(parents=True, exist_ok=True)
    dur = DURACAO[desenho]
    clipe = CLIPE_16 if fmt == "16x9" else CLIPE_9
    wav = BASE / f"{desenho}_{fmt}" / "sfx.wav"
    sfx_f4.trilha(eventos, dur, wav, volume_sfx())
    destino = SAIDA / f"{desenho}_{fmt}.mp4"
    fc = ("[0:v][1:v]overlay=0:0:eof_action=pass:format=auto,format=yuv420p[v];"
          "[0:a]volume=0.8[a0];[2:a]volume=1.0[a1];[a0][a1]amix=inputs=2:normalize=0:duration=first[a]")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(clipe), "-c:v", "libvpx-vp9", "-i", str(webm), "-i", str(wav),
                    "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", f"{dur:.2f}", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                    "-c:a", "aac", "-b:a", "160k", str(destino)], check=True)
    png = SAIDA / f"{desenho}_{fmt}.png"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(QUADRO_S[desenho]), "-i", str(destino), "-frames:v", "1", str(png)], check=True)
    return destino, png


def main(desenhos, formatos):
    if not kit_hf.disponivel():
        raise SystemExit("Node/HyperFrames indisponíveis.")
    preparar_fundos()
    d = f3.dados()
    _, _, icone_item = kit_hf._ddragon()
    relatorio = {}
    import short_v2
    riot = d["riot"]
    off = short_v2.offset_riot(f3.PROJ, riot)
    conflitos = {"16x9": janela_livre(riot, 1862 - off, CLIPE_S), "9x16": janela_livre(riot, achar_janela_calma(riot), CLIPE_S)}
    for fmt in formatos:
        for nome in desenhos:
            pasta, ev = DESENHOS[nome](d, icone_item, fmt)
            print("render", nome, fmt, flush=True)
            webm = kit_hf._render_um(pasta)
            caixa = caixa_alfa(webm, FORMATOS[fmt][0])
            toca, dentro = checar_zonas(caixa, fmt)
            mp4, png = sobrepor(nome, fmt, webm, ev)
            relatorio[f"{nome}_{fmt}"] = {"caixa": caixa, "toca_zonas_proibidas": toca, "dentro_da_zona_livre": dentro, "duracao_s": DURACAO[nome],
                                        "eventos_importantes_na_janela_de_teste": conflitos[fmt]}
            print(f"  caixa {caixa} · proibidas tocadas: {toca or 'nenhuma'} · dentro da zona livre: {dentro} -> {mp4.name}", flush=True)
    (SAIDA / "zonas_relatorio.json").write_text(json.dumps(relatorio, ensure_ascii=False, indent=1), encoding="utf-8")
    return relatorio


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--teste" not in sys.argv:
        raise SystemExit("Módulos F4 desativados por padrão: rode com --teste para gerar as amostras (nada é integrado ao pipeline).")
    ds = [a for a in sys.argv[1:] if a in DESENHOS] or list(DESENHOS)
    fs = ["16x9"] if "--so16" in sys.argv else ["9x16"] if "--so9" in sys.argv else ["16x9", "9x16"]
    main(ds, fs)
