"""Checagem técnica LOCAL de um MASTER/VERTICAL na resolução original (Bruno, 22/11 — regra 10).

Não é IA: são medições do ffmpeg/ffprobe sobre o arquivo final + quadros em resolução cheia para o coordenador
(Claude) inspecionar nitidez, legendas, efeitos e artefatos. Grava trabalho/estudio/<nome>/tecnica.json.

  .venv\\Scripts\\python.exe scripts\\checagem_tecnica.py medir <master.mp4> [--quadros 12.5,37,630]
  .venv\\Scripts\\python.exe scripts\\checagem_tecnica.py visual <master.mp4> --ok|--reprova "o que foi visto"

aprovado_tecnico = medições automáticas OK + inspeção visual registrada como OK, para o MESMO sha256.
"""
import json
import math
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import integridade  # noqa: E402

PASTA = integridade.PASTA
EST = PASTA / "trabalho" / "estudio"
SR_ECO = 48000
ECO_MAX = 2.0          # 18/12: mesma medida e limite da trava dos Shorts (1 = sem eco; 12/12 16:12 com eco deu 5–6)
LUMA_1O_QUADRO = 26    # 18/12: primeiro quadro (t = 0,08 s) não pode ser preto: vira a capa no TikTok/Shorts
LUMA_JOGO_VERTICAL = 16


def _som(p, ini, dur):
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{ini:.2f}", "-t", f"{dur:.2f}", "-i", str(p), "-map", "0:a:0",
                        "-ac", "1", "-ar", str(SR_ECO), "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.float32).astype(float)


def _eco(x, lo=200, hi=9000):
    """Eco de ~54 ms (Rita duplicada na gravação): pico do cepstro em 51–57 ms / vizinhança 62–98 ms. 1 = sem eco."""
    import numpy as np
    x = x / (x.std() + 1e-12)
    M = 24000
    w = np.hanning(M)
    P = [abs(np.fft.rfft(x[i:i + M] * w, 2 * M)) ** 2 for i in range(0, len(x) - M, M // 6)]
    if not P:
        return None
    q = np.log(np.array(P) + 1e-9).mean(0)
    fr = np.fft.rfftfreq(2 * M, 1 / SR_ECO)
    q = q[(fr >= lo) & (fr < hi)]
    q = q - np.convolve(np.pad(q, 150, mode="edge"), np.ones(301) / 301, "valid")
    c = abs(np.fft.ifft(q * np.hanning(len(q))))
    k = lambda a: int(round(a * (hi - lo) / 1000))
    return math.sqrt((c[k(51):k(57)] ** 2).mean() / (c[k(62):k(98)] ** 2).mean())


def eco_forca(p, duracao, janela=20.0):
    """Pior eco entre janelas de 20 s do arquivo inteiro (trecho com a Rita duplicada sobe para 5–6)."""
    valores = []
    t = 0.0
    while t < duracao - 5:
        x = _som(p, t, min(janela, duracao - t))
        if len(x) > SR_ECO * 5 and x.std() > 1e-4:
            v = _eco(x)
            if v is not None:
                valores.append((round(v, 2), round(t, 1)))
        t += janela
    return max(valores) if valores else (None, None)


def _luma(p, t, crop=None):
    """Brilho médio (Y 0–255) de um quadro; crop = 'w:h:x:y'."""
    import numpy as np
    vf = ("crop=" + crop + "," if crop else "") + "scale=160:-2,format=gray"
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(p), "-frames:v", "1", "-vf", vf,
                        "-f", "rawvideo", "-"], capture_output=True)
    a = np.frombuffer(r.stdout, np.uint8)
    return float(a.mean()) if a.size else 0.0


def capa_vertical(p, pasta, ate=3.5):
    """Quadro mais claro e nítido dos primeiros 3,5 s, salvo como capa_vertical.png (resolução original)."""
    import cv2
    import numpy as np
    pasta.mkdir(parents=True, exist_ok=True)
    melhor = None
    for t in np.arange(0.1, ate, 0.4):
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(p), "-frames:v", "1",
                            "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
        img = cv2.imdecode(np.frombuffer(r.stdout, np.uint8), cv2.IMREAD_COLOR) if r.stdout else None
        if img is None:
            continue
        cinza = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        nota = float(cinza.mean()) * float(cv2.Laplacian(cinza, cv2.CV_64F).var()) ** 0.5
        if melhor is None or nota > melhor[0]:
            melhor = (nota, float(t), img, float(cinza.mean()))
    if melhor is None:
        return None
    out = pasta / "capa_vertical.png"
    cv2.imwrite(str(out), melhor[2])
    return {"arquivo": str(out.relative_to(PASTA)).replace("\\", "/"), "t_s": round(melhor[1], 2),
            "luma": round(melhor[3], 1)}


def _streams(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,start_time,duration",
                        "-of", "json", str(p)], capture_output=True, text=True, check=True)
    return {s["codec_type"]: s for s in json.loads(r.stdout)["streams"]}


def _passada(p):
    """Uma decodificação só: tela preta, imagem congelada e loudness (EBU R128 com true peak)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p),
                        "-vf", "blackdetect=d=0.5:pix_th=0.10,freezedetect=n=0.003:d=2",
                        "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    e = r.stderr
    pretos = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", e)]
    ini = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", e)]
    fim = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", e)]
    congelados = [(a, fim[i] if i < len(fim) else None) for i, a in enumerate(ini)]
    resumo = e[e.rfind("Summary:"):]
    lufs = re.search(r"I:\s+(-?[\d.]+) LUFS", resumo)
    tp = re.search(r"Peak:\s+(-?[\d.]+) dBFS", resumo)
    return pretos, congelados, (float(lufs.group(1)) if lufs else None), (float(tp.group(1)) if tp else None)


def quadros(p, tempos, pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    feitos = []
    for t in tempos:
        out = pasta / f"q_{t:07.2f}.png"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", str(p),
                        "-frames:v", "1", str(out)], check=True)   # PNG sem perda, resolução original
        feitos.append(str(out.relative_to(PASTA)).replace("\\", "/"))
    return feitos


def medir(video, extra=()):
    video = integridade.caminho(video)
    f = integridade.exigir_final(video)
    f = integridade.ficha(video)
    s = _streams(video)
    va = abs(float(s["video"].get("start_time", 0)) - float(s["audio"].get("start_time", 0)))
    dur_dif = abs(float(s["video"].get("duration", 0)) - float(s["audio"].get("duration", 0)))
    pretos, cong, lufs, tp = _passada(video)
    d = f["duracao_s"]
    pretos_meio = [x for x in pretos if x[0] > 0.5 and x[1] < d - 0.5]
    vertical = f["classe"] == "VERTICAL"
    eco, eco_t = eco_forca(video, d)
    luma0 = _luma(video, 0.08)
    W, H = f["largura"], f["altura"]
    jogo = None
    if vertical:   # topo e meio do 9:16 (onde fica o jogo) não podem estar pretos
        jogo = {f"{t:.1f}s": [round(_luma(video, t, f"{W}:{H // 3}:0:0"), 1), round(_luma(video, t, f"{W}:{H // 3}:0:{H // 3}"), 1)]
                for t in (1.0, d / 2, max(1.0, d - 2))}
    criterios = {
        "classe final (MASTER/VERTICAL)": f["classe"] in ("MASTER", "VERTICAL"),
        "resolução >= 1920x1080 / 1080x1920": min(f["largura"], f["altura"]) >= 1080 and max(f["largura"], f["altura"]) >= 1920,
        "fps >= 59": f["fps"] >= 59,
        "bitrate de vídeo >= 8 Mbps": f["bitrate_video_kbps"] >= 8000,
        "loudness -14 ± 1 LUFS": lufs is not None and abs(lufs + 14) <= 1,
        "true peak <= -1 dBTP": tp is not None and tp <= -1.0,
        "início áudio/vídeo alinhado (< 50 ms)": va < 0.05,
        "duração áudio x vídeo (< 100 ms)": dur_dif < 0.1,
        "sem tela preta no meio (> 0,5 s)": not pretos_meio,
        f"eco <= {ECO_MAX:g} (1 = sem eco)": eco is None or eco <= ECO_MAX,
        f"primeiro quadro visível (luma >= {LUMA_1O_QUADRO})": luma0 >= LUMA_1O_QUADRO,
    }
    if vertical:
        criterios[f"área do jogo visível no vertical (topo e meio >= {LUMA_JOGO_VERTICAL})"] = all(
            min(v) >= LUMA_JOGO_VERTICAL for v in jogo.values())
    passo = 60 if d > 180 else 6
    tempos = sorted({round(t, 2) for t in [*range(1, int(d), passo), *extra] if 0 <= t < d})
    pasta = EST / video.stem
    res = {"quando": datetime.now().isoformat(timespec="seconds"), "feito_por": "checagem técnica local (ffmpeg/ffprobe), não IA",
           "master": f, "medidas": {"lufs_integrado": lufs, "true_peak_dbtp": tp, "inicio_av_s": round(va, 4),
                                    "dif_duracao_av_s": round(dur_dif, 4), "telas_pretas": pretos,
                                    "imagem_congelada_2s": cong, "eco_forca": eco, "eco_pior_em_s": eco_t,
                                    "luma_primeiro_quadro": round(luma0, 1), "luma_jogo_vertical_topo_meio": jogo},
           "criterios": criterios, "automatico_ok": all(criterios.values()),
           "quadros_resolucao_original": quadros(video, tempos, pasta / "quadros_master"),
           "capa_vertical": capa_vertical(video, pasta) if vertical else None,
           "inspecao_visual": None, "aprovado_tecnico": False,
           "limites": "Sincronia labial não é medida automaticamente; congelamento pode ser legítimo (tela de loading/morte)."}
    (pasta / "tecnica.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def visual(video, ok, nota):
    video = integridade.caminho(video)
    arq = EST / video.stem / "tecnica.json"
    res = json.loads(arq.read_text(encoding="utf-8"))
    if res["master"]["sha256"] != integridade.sha256(video):
        raise SystemExit("O MASTER mudou depois da medição: rode 'medir' de novo.")
    res["inspecao_visual"] = {"quando": datetime.now().isoformat(timespec="seconds"), "ok": ok, "nota": nota,
                              "feito_por": "Claude (coordenador), quadros PNG em resolução original"}
    res["aprovado_tecnico"] = bool(res["automatico_ok"] and ok)
    arq.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "medir":
        extra = [float(x) for x in a[a.index("--quadros") + 1].split(",")] if "--quadros" in a else []
        r = medir(a[1], extra)
        print(json.dumps({k: r[k] for k in ("medidas", "criterios", "automatico_ok")}, ensure_ascii=False, indent=1))
        print(f"{len(r['quadros_resolucao_original'])} quadros em trabalho/estudio/{Path(a[1]).stem}/quadros_master/")
    elif a and a[0] == "visual":
        ok = "--ok" in a
        nota = a[a.index("--ok" if ok else "--reprova") + 1]
        print(json.dumps(visual(a[1], ok, nota)["aprovado_tecnico"]))
    else:
        print(__doc__)
