"""Shorts do dia (19/11) no estilo Rift Pop v2 + REDIMENSIONAMENTO pedido pelo Bruno em 19/11:
"nos shorts lembre de redimensionamento para pegar o campo de visão todo da jogada".

Câmera nova (substitui a render_jogo da v2 só aqui, sem alterar a v2):
  - calmo: recorte vertical 9:16 seguindo o campeão (zoom ~1,5x), como na v2;
  - jogada (kill/luta da Riot por perto ou inimigos espalhados na tela): a janela ABRE até a tela inteira 16:9;
    o jogo é redimensionado pra caber na largura (1080) e o fundo vertical vira a mesma imagem ampliada, borrada e escura.
    A abertura é suave (abre em ~0,3 s, fecha em ~1 s) e a faixa fica no meio da tela (texto em cima, legenda embaixo).
Uso: .venv\\Scripts\\python.exe -X utf8 scripts\\short_dia.py [nome ...]      (saída: saida/shorts_2026-11-19/)
Não publica.
"""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import short_rift_pop as rp  # noqa: E402
import short_rift_pop_v2 as v2  # noqa: E402

ps, V2 = rp.ps, rp.V2
FPS, W, H = rp.FPS, rp.W, rp.H
v2.OUT = RAIZ / "saida" / "shorts_2026-11-19"
v2.TMP = rp.TMP = RAIZ / "trabalho" / "shorts_2026-11-19"
rp.CENTRO_GRANDE = (540, 1300, 1.2)          # reação: webcam grande ABAIXO da faixa do jogo
rp.ANCORAS = [(262, 1290), (818, 1290)]           # webcam sempre embaixo da faixa (não tapa a jogada); pula esquerda/direita

CAM_ROSTO = {"2026-11-19_17-12-17": (680, 160, 720, 720), "2026-11-19_18-45-35": (780, 260, 720, 720),
             "2026-11-19_16-20-25": (680, 160, 720, 720)}
LARG_MAX = 1560             # aberto: até 1560 px da fonte (faixa ~750 px de altura; 1920 deixava a faixa pequena demais)
CAMERA = __import__("os").environ.get("SHORTS_CAMERA", "alvos").strip().lower()   # padrão "alvos" (aprovado 21/11); "aberta" = câmera de 19/11 (SHORTS_CAMERA=aberta)
CENTRO_FAIXA = 700          # centro vertical da faixa 16:9 quando a câmera abre de vez


def rec(proj, relo):
    g0 = datetime.strptime(proj, "%Y-%m-%d_%H-%M-%S")
    h, m, s = (int(x) for x in relo.split(":"))
    return (g0.replace(hour=h, minute=m, second=s) - g0).total_seconds()


def eventos_riot(proj):
    """Segundos da gravação com kill de qualquer time (para abrir a câmera) e kills/mortes do Bruno (soco de zoom)."""
    T = RAIZ / "trabalho" / proj
    todas, minhas = [], []
    for f in sorted(T.glob("riot_j*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        ex = json.loads((T / f.name.replace("riot_", "riot_extra_")).read_text(encoding="utf-8"))
        U = json.loads((T / "falas_log.json").read_text(encoding="utf-8"))
        a, b = r["inicio_jogo_na_gravacao_s"] - 60, r["inicio_jogo_na_gravacao_s"] + 60
        offs = [e["t"] - e["g"] for e in U if e.get("g") and a < e["t"] - e["g"] < b]
        off = float(np.median(offs)) if offs else r["inicio_jogo_na_gravacao_s"]
        todas += [off + k["t"] for k in ex["placar_kills"]]
        minhas += [off + k["t"] for k in r["kills"] + r["mortes"] if "vitima" in k]
    return sorted(todas), sorted(minhas)


def trilha_aberta(a, b, impactos, kills, passo=0.25):
    """(t, cx, cy, abertura) — abertura 0 = 9:16 apertado; 1 = tela inteira 16:9."""
    cap = cv2.VideoCapture(str(rp.REC))
    pts, eu = [], (960.0, 480.0)
    t = a
    while t <= b + 1e-6:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        alvos = []
        if ok:
            br = V2._barras(fr)
            if br["verde"]:
                eu = min(br["verde"], key=lambda p: abs(p[0] - eu[0]) + abs(p[1] - eu[1]))
            alvos = [p for p in br["vermelho"] if abs(p[0] - eu[0]) < 900 and abs(p[1] - eu[1]) < 480]
        xs = [eu[0]] + [p[0] for p in alvos]
        ys = [eu[1] + 70] + [p[1] + 70 for p in alvos]
        larg = max(xs) - min(xs) + 420
        ab = float(np.clip((larg - 608) / (1920 - 608), 0, 1))
        if any(k - 8 <= t <= k + 4 for k in kills):             # jogada pela Riot: abre de vez
            ab = max(ab, 1.0)
        elif len(alvos) >= 2:
            ab = max(ab, 0.6)
        pts.append([t - a, (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, ab])
        t += passo
    cap.release()
    arr = np.array(pts)
    from scipy.ndimage import median_filter
    arr[:, 1:3] = median_filter(arr[:, 1:3], size=(5, 1), mode="nearest")
    sm, ult = [], None
    for p in arr:
        if ult is None:
            ult = p[1:].copy()
        else:
            k = 0.55 if p[3] > ult[2] else 0.06              # abre depressa (~0,3 s), fecha devagar (~1 s+)
            ult = np.array([0.75 * ult[0] + 0.25 * p[1], 0.75 * ult[1] + 0.25 * p[2], ult[2] + k * (p[3] - ult[2])])
        sm.append([p[0], *ult])
    return np.array(sm)


def render_jogo_aberto(a, b, impactos, dest, vitoria=None, kills=()):
    if dest.exists():
        return dest
    tab = rp.intervalos_tab(a, b, vitoria)
    dest.with_suffix(".tab.json").write_text(json.dumps(tab), encoding="utf-8")
    if CAMERA == "alvos":                     # 21/11: enquadramento por alvos (enquadramento.py); padrão = câmera aberta de 19/11
        import enquadramento
        tr = enquadramento.trilha_alvos(rp.REC, a, b, kills)
    else:
        tr = trilha_aberta(a, b, impactos, kills)
    n = int(round((b - a) * FPS))
    tq = np.arange(n) / FPS
    cx, cy, ab = (np.interp(tq, tr[:, 0], tr[:, i]) for i in (1, 2, 3))
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(rp.REC), "-r", str(FPS),
                            "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=10 ** 8)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", *ps.ENC, str(dest)], stdin=subprocess.PIPE)
    bx, by, bw, bh = rp.BLUR_CAM_JOGO
    tam = 1920 * 1080 * 3
    for i in range(n):
        buf = dec.stdout.read(tam)
        if len(buf) < tam:
            break
        fr = np.frombuffer(buf, np.uint8).reshape(1080, 1920, 3).copy()
        roi = fr[by:by + bh, bx:bx + bw]
        # 20/11 (Bruno): "não é pra tentar tirar o sofá do fundo" → a webcam embutida no jogo fica como foi gravada
        t = tq[i]
        if any(x0 <= t <= x1 for x0, x1 in tab):
            fr = (cv2.GaussianBlur(fr, (0, 0), 18) * 0.85).astype(np.uint8)
        tremor = sum(14 * np.sin(95 * t) * max(0.0, 1 - abs(t - (t0 - a)) / 0.35) for t0 in impactos if a <= t0 <= b)
        A = float(ab[i])
        # recorte da fonte: altura vai de 700 (apertado) a 1080; largura de 9:16 até 16:9
        h = 700 + (1080 - 700) * min(1.0, A * 1.6)
        w = h * 9 / 16 + (LARG_MAX - h * 9 / 16) * A
        x0 = float(np.clip(cx[i] - w / 2 + tremor, 0, 1920 - w))
        y0 = float(np.clip(cy[i] - h * 0.46 + 0.6 * tremor, 0, 1080 - h))
        s = W / w                                              # cabe na largura
        oh = h * s                                             # altura da faixa na saída (1920 no apertado → ~608 na tela inteira)
        if oh >= H - 2:                                        # modo apertado: preenche a tela toda
            M = np.float32([[H / h, 0, -x0 * H / h + (W - w * H / h) / 2], [0, H / h, -y0 * H / h]])
            out = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR)
        else:                                                  # aberto: faixa redimensionada + fundo borrado
            fundo = cv2.resize(fr[:, 420:1500], (W, H), interpolation=cv2.INTER_LINEAR)
            out = (cv2.GaussianBlur(fundo, (0, 0), 25) * 0.4).astype(np.uint8)
            yc = CENTRO_FAIXA * A + (H / 2) * (1 - A)
            oy = float(np.clip(yc - oh / 2, 0, H - oh))
            M = np.float32([[s, 0, -x0 * s], [0, s, -y0 * s + oy]])
            faixa = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            m = np.zeros((H, W), np.uint8)
            m[int(oy):int(oy + oh), :] = 255
            out[m > 0] = faixa[m > 0]
            if oh < H - 60:
                cv2.line(out, (0, int(oy)), (W, int(oy)), (61, 210, 255), 3)
                cv2.line(out, (0, int(oy + oh) - 1), (W, int(oy + oh) - 1), (61, 210, 255), 3)
        enc.stdin.write(out.tobytes())
    dec.stdout.close()
    dec.wait()
    enc.stdin.close()
    enc.wait()
    return dest


CORRIGE_FALAS = {   # (início, fim, falante, texto exato ouvido) — conferido no áudio
    "pede_corte_pro_editor": [("19:48:09", "19:48:21", "R", "Editor, clip those last four kills, please. C-L-I-P."),
                              ("19:48:33", "19:48:37", "G", "Putz, o nosso Miss Fortune foi eliminado pela Vayne.")],
    "tudo_da_certo": [("17:27:34", "17:27:38", "R", "Mais uma barricada com pouca vida? Você é muito ganancioso."),
                      ("17:28:48", "17:28:54", "G", "Pois é, Brunão, lá vem ela com a planilha de novo, mas ela tá certa!")],
}

SHORTS = {
    "pede_corte_pro_editor": dict(proj="2026-11-19_18-45-35",
        trechos=[("19:47:19", "19:47:32"), ("19:48:05", "19:48:26"), ("19:48:33", "19:48:49")],
        gancho="PEDI PRO EDITOR\nUM CORTE…", saltos={}, chaves=["corte", "clip", "soneca"],
        memes=[("19:48:12", "sunglasses", 2.2), ("19:48:31", "skull", 2.6), ("19:48:43", "clown", 2.4)]),
    "tudo_da_certo": dict(proj="2026-11-19_17-12-17",
        trechos=[("17:24:01", "17:24:08"), ("17:27:33", "17:28:02"), ("17:28:28", "17:28:36"), ("17:28:44", "17:28:54")],
        gancho="TUDO QUE EU FAÇO\nDÁ CERTO", saltos={1: "3 MINUTOS DEPOIS…"}, chaves=["certo", "ganancioso", "razão"],
        memes=[("17:24:05", "sunglasses", 2.0), ("17:27:58", "skull", 2.6), ("17:28:49", "joy", 2.4)]),
    "quadra_kill_final": dict(proj="2026-11-19_18-45-35",
        trechos=[("19:54:32", "19:55:10"), ("19:55:56", "19:56:04")],
        gancho="FOI QUADRA KILL\nISSO?!", saltos={}, chaves=["quadra", "doido"],
        memes=[("19:54:50", "fire", 2.4), ("19:55:58", "joy", 2.2)]),
    "doze_a_oito": dict(proj="2026-11-19_18-45-35",
        trechos=[("19:38:59", "19:39:53")],
        gancho="A IA DISSE QUE A GENTE\nTÁ PERDENDO…", saltos={}, chaves=["perdendo", "vencendo", "delirando"],
        memes=[("19:39:25", "sunglasses", 2.0), ("19:39:41", "clown", 2.6)]),
}


def transcricao_trechos(nome, proj, segs, cam_mic="0:a:1"):
    """A transcrição das gravações inteiras (trilha mix) perde falas do Bruno. Aqui, só nos trechos do Short:
    microfone (0:a:1) = Bruno; mix (0:a:0) sem as palavras que coincidem com o microfone = Rita/Gomes (pelo log, por texto)."""
    import difflib
    from whisper_gpu import carregar_modelo
    pasta = RAIZ / "trabalho" / "shorts_2026-11-19" / f"tx_{nome}"
    if (pasta / "transcricao_medium.json").exists():
        return f"shorts_2026-11-19/tx_{nome}"
    m = carregar_modelo("medium")
    U = json.loads((RAIZ / "trabalho" / proj / "falas_log.json").read_text(encoding="utf-8"))
    ias = [e for e in U if e["s"] in ("AI", "GOMES")]

    def tx(trilha, a, b):
        y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.2f}", "-t", f"{b - a:.2f}", "-i", str(rp.REC), "-map", trilha,
                                          "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, "<f4")
        out, _ = m.transcribe(y, language="pt", vad_filter=True, word_timestamps=True, condition_on_previous_text=False)
        return [[(round(a + w.start, 2), round(a + w.end, 2), w.word) for w in (s.words or [])] for s in out if s.words]

    segs_out, lab = [], []
    for a, b in segs:
        a, b = a - 2, b + 2
        mic = tx(cam_mic, a, b)
        faixas_b = [(w[0] - 0.05, w[1] + 0.05) for g in mic for w in g]      # palavra a palavra: fala sobreposta da IA não some
        for g in mic:
            segs_out.append(g)
            lab.append("B")
        for g in tx("0:a:0", a, b):
            g = [w for w in g if not any(x0 <= (w[0] + w[1]) / 2 <= x1 for x0, x1 in faixas_b)]
            if not g:
                continue
            txt = "".join(w[2] for w in g).strip().lower()
            cand = [e for e in ias if abs(e["t"] - g[0][0]) < 15]
            melhor = max(cand, key=lambda e: difflib.SequenceMatcher(None, txt, e["x"].lower()).ratio(), default=None)
            if melhor is None or difflib.SequenceMatcher(None, txt, melhor["x"].lower()).ratio() < 0.3:
                continue                                          # anúncio do jogo / ruído: fora das legendas
            segs_out.append(g)
            lab.append("R" if melhor["s"] == "AI" else "G")
    for x, y, q, frase in CORRIGE_FALAS.get(nome, []):            # trecho que o Whisper (em PT) embaralhou: texto real, tempos repartidos
        x, y = rec(proj, x), rec(proj, y)
        keep = [(g, l) for g, l in zip(segs_out, lab) if not (x <= (g[0][0] + g[-1][1]) / 2 <= y and l == q)]
        segs_out, lab = [g for g, _ in keep], [l for _, l in keep]
        ps_ = frase.split()
        d = (y - x) / len(ps_)
        segs_out.append([(round(x + i * d, 2), round(x + (i + 1) * d - 0.05, 2), " " + p) for i, p in enumerate(ps_)])
        lab.append(q)
    pasta.mkdir(parents=True, exist_ok=True)
    S = [{"inicio": g[0][0], "fim": g[-1][1], "texto": "".join(w[2] for w in g).strip(), "palavras": g} for g in segs_out]
    L = [[s["inicio"], s["fim"], q, s["texto"], 0] for s, q in zip(S, lab)]
    (pasta / "transcricao_medium.json").write_text(json.dumps({"segmentos": S}, ensure_ascii=False, indent=0), encoding="utf-8")
    (pasta / "legendas_auto.json").write_text(json.dumps(L, ensure_ascii=False, indent=0), encoding="utf-8")
    for l in sorted(L):
        print(f"   {datetime.fromtimestamp(datetime.strptime(proj, '%Y-%m-%d_%H-%M-%S').timestamp() + l[0]).strftime('%H:%M:%S')} {l[2]} {l[3]}")
    return f"shorts_2026-11-19/tx_{nome}"


def produzir(nome):
    c = SHORTS[nome]
    proj = c["proj"]
    rp.REC = RAIZ / "entrada" / (proj.replace("_", " ", 1) + ".mp4")
    g0 = datetime.strptime(proj, "%Y-%m-%d_%H-%M-%S")
    rp.CAMV = min((RAIZ / "entrada").glob(f"CAM_{proj[:10]}_*.mp4"),
                  key=lambda f: abs((datetime.strptime(f.stem[4:], "%Y-%m-%d_%H-%M-%S") - g0).total_seconds()))
    rp.CAM_OFF = -0.10 - (datetime.strptime(rp.CAMV.stem[4:], "%Y-%m-%d_%H-%M-%S") - g0).total_seconds()
    rp.CAM_ROSTO = CAM_ROSTO[proj]
    todas, minhas = eventos_riot(proj)
    segs = [(rec(proj, x), rec(proj, y)) for x, y in c["trechos"]]
    imp = [t for t in minhas if any(a <= t <= b for a, b in segs)]
    rp.PROJ = transcricao_trechos(nome, proj, segs)
    v2.render_jogo = lambda a, b, impactos, dest, vitoria=None: render_jogo_aberto(a, b, impactos, dest, vitoria, kills=todas)
    v2.SHORTS[nome] = {"segs": segs, "gancho": c["gancho"], "saltos": c["saltos"], "chaves": c["chaves"], "reacoes": [],
                       "memes": [(rec(proj, t), em, d) for t, em, d in c["memes"]], "impactos": imp}
    return v2.produzir(nome)


# 21/11: Shorts de outra partida = arquivo de configuração (SHORTS_CFG=<json>) com pastas, recorte da webcam e
# os Shorts (mesmo formato do dicionário SHORTS). Sem ele, tudo fica como em 19/11.
import os as _os  # noqa: E402
if _os.environ.get("SHORTS_CFG"):
    _c = json.loads(Path(_os.environ["SHORTS_CFG"]).read_text(encoding="utf-8"))
    v2.OUT = RAIZ / _c["out"]
    v2.TMP = rp.TMP = RAIZ / _c["tmp"]
    v2.OUT.mkdir(parents=True, exist_ok=True)
    v2.TMP.mkdir(parents=True, exist_ok=True)
    CAM_ROSTO.update({k: tuple(v) for k, v in _c.get("cam_rosto", {}).items()})
    SHORTS = {k: {**v, "trechos": [tuple(x) for x in v["trechos"]], "memes": [tuple(x) for x in v.get("memes", [])],
                  "saltos": {int(i): t for i, t in v.get("saltos", {}).items()}} for k, v in _c["shorts"].items()}
    CORRIGE_FALAS.update({k: [tuple(x) for x in v] for k, v in _c.get("corrige", {}).items()})

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for nm in sys.argv[1:] or list(SHORTS):
        produzir(nm)
