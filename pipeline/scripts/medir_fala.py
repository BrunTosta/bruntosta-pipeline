"""medir_fala.py — quanto o Bruno falou numa gravação (04/12, cobrança do plano canal-crescimento).

Uso: .venv\\Scripts\\python.exe scripts\\medir_fala.py [gravacao.mp4]   (sem argumento: a mais recente da entrada)
Lê a faixa do microfone (0:a:1, a mesma que o Novo Editor transcreve), mede por volume:
  % do tempo falando, maior silêncio, fala por bloco de 5 min, e, se houver log do provocador,
  quantas perguntas da Rita ele respondeu (falou em até 10 s).
Grava trabalho/fala/<gravacao>.json e soma uma linha em trabalho/fala/historico.csv (para cobrar semana a semana).
"""
import csv
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent.parent
ENTRADA = AQUI / "entrada"
SAIDA = AQUI / "trabalho" / "fala"
JANELA = 0.5   # s por medida


def gravacao_mais_recente():
    vids = [p for p in ENTRADA.glob("20*.mp4")]
    return max(vids, key=lambda p: p.stat().st_mtime) if vids else None


def niveis(video, faixa=1):
    cmd = ["ffmpeg", "-v", "error", "-i", str(video), "-map", f"0:a:{faixa}", "-ac", "1", "-ar", "8000",
           "-f", "s16le", "-"]
    raw = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.int16).astype(np.float32)
    n = int(8000 * JANELA)
    raw = raw[: len(raw) // n * n].reshape(-1, n) / 32768
    return np.sqrt((raw ** 2).mean(axis=1))


def main(video):
    rms = niveis(video)
    chao = np.percentile(rms, 20)
    fala = rms > max(chao * 4, 0.01)
    fala = np.convolve(fala.astype(float), np.ones(3), "same") > 0   # junta sílabas separadas por 0,5 s
    dur = len(rms) * JANELA
    pct = 100 * fala.mean()
    # maior silêncio
    maior, atual = 0, 0
    for f in fala:
        atual = 0 if f else atual + 1
        maior = max(maior, atual)
    bloco = int(300 / JANELA)
    blocos = [round(100 * fala[i:i + bloco].mean()) for i in range(0, len(fala), bloco)]
    res = {"gravacao": video.name, "duracao_min": round(dur / 60, 1), "pct_falando": round(pct, 1),
           "maior_silencio_s": round(maior * JANELA), "pct_por_5min": blocos}
    # perguntas do provocador
    m = re.match(r"(\d{4}-\d{2}-\d{2}) (\d{2})-(\d{2})-(\d{2})", video.stem)
    if m:
        ini = datetime.strptime("".join(m.groups()), "%Y-%m-%d%H%M%S")
        logs = AQUI / "trabalho" / "coach_lol" / "provocador"
        perguntas = []
        for dia in {ini.date(), (ini + timedelta(seconds=dur)).date()}:
            f = logs / f"{dia:%Y%m%d}.jsonl"
            if f.exists():
                for linha in f.read_text(encoding="utf-8").splitlines():
                    p = json.loads(linha)
                    t = (datetime.fromisoformat(p["hora"]) - ini).total_seconds()
                    if 0 <= t <= dur:
                        a, b = int((t + 3) / JANELA), int((t + 13) / JANELA)   # pergunta dura ~3 s; resposta em 10 s
                        perguntas.append({**p, "t_video": round(t), "respondeu": bool(fala[a:b].any())})
        if perguntas:
            res["perguntas"] = perguntas
            res["respondidas"] = f"{sum(p['respondeu'] for p in perguntas)}/{len(perguntas)}"
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / f"{video.stem}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    hist = SAIDA / "historico.csv"
    novo = not hist.exists()
    with open(hist, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if novo:
            w.writerow(["gravacao", "duracao_min", "pct_falando", "maior_silencio_s", "respondidas"])
        w.writerow([video.name, res["duracao_min"], res["pct_falando"], res["maior_silencio_s"], res.get("respondidas", "")])
    print(json.dumps({k: v for k, v in res.items() if k != "perguntas"}, ensure_ascii=False))


if __name__ == "__main__":
    v = Path(sys.argv[1]) if len(sys.argv) > 1 else gravacao_mais_recente()
    main(v)
