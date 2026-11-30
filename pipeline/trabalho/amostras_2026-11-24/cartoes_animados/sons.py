"""Efeitos sonoros dos cartões animados (26/11) — todos sintetizados aqui, sem licença de terceiros.
Lê <cartão>/sons.json (tempos gravados pelo gerar.py) e junta ao <cartão>.mp4 → <cartão>_som.mp4. Experimento."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

SR = 48000
AQUI = Path(__file__).parent
rng = np.random.default_rng(3)


def bp(x, f0, f1):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f < f0) | (f > f1)] = 0
    return np.fft.irfft(X, len(x))


def whoosh(d=0.55):
    n = int(d * SR); t = np.linspace(0, 1, n)
    return bp(rng.standard_normal(n), 300, 5000) * np.exp(-((t - 0.45) ** 2) / 0.04) * 0.22


def tick(d=0.035):
    n = int(d * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 160) + bp(rng.standard_normal(n), 3000, 9000) * np.exp(-t * 300) * 0.3) * 0.10


def riser(d=1.2):
    n = int(d * SR); t = np.arange(n) / SR
    f = 180 + 420 * (t / d) ** 2
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * (t / d) * np.exp(-((t - d) ** 2) / 0.02 * 0) * 0.05


def ding(d=1.4):
    n = int(d * SR); t = np.arange(n) / SR
    return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, a, k in ((1318.5, .5, 4), (1975.5, .3, 5), (2637, .18, 7))) * 0.16


def pop(d=0.16):
    n = int(d * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (520 + 900 * np.exp(-t * 40)) * t) * np.exp(-t * 28) * 0.16


def shimmer(d=1.0):
    n = int(d * SR); t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * (5 + i)) for i, f in enumerate((2093, 2637, 3136, 4186))) / 4 * 0.12 * np.minimum(1, t * 40)


def out(d=0.45):
    return whoosh(d)[::-1] * 0.6


FX = {"whoosh": whoosh, "ticks": tick, "riser": riser, "ding": ding, "pops": pop, "shimmer": shimmer, "out": out}


def montar(nome):
    cfg = json.loads((AQUI / nome / "sons.json").read_text(encoding="utf-8"))
    N = int(cfg["dur"] * SR)
    y = np.zeros(N + SR)
    for k, ts in cfg["sons"].items():
        for t in ts:
            s = FX[k](); i = int(t * SR)
            y[i:i + len(s)] += s[:len(y) - i]
    y = y[:N]
    st = np.stack([y, y], 1).astype("<f4")
    wav = AQUI / f"{nome}_sfx.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", str(wav)], input=st.tobytes(), check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(AQUI / f"{nome}.mp4"), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", str(AQUI / f"{nome}_som.mp4")], check=True)
    print(nome, "ok")


if __name__ == "__main__":
    for n in sys.argv[1:]:
        montar(n)
