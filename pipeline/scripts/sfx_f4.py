"""Efeitos sonoros dos overlays da F4 (14/11) — SINTETIZADOS aqui (sem direitos, sem downloads, sem banco externo).
Reaproveita whoosh/impacto/brilho/sobe do sfx_din.py (sem alterá-lo) e soma 'pop' e 'tick', curtos e suaves, para o aparecimento de ícones,
números e marcadores. Origem de todos os sons: matemática (ruído filtrado e senoides) = risco de direitos VERDE.
  trilha(eventos, total, destino, volume=0.55) -> .wav estéreo 48 kHz; eventos = [(tipo, t_segundos)]
"""
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sfx_din  # noqa: E402

SR = sfx_din.SR


def pop(dur=0.12):
    """Bolha curta que sobe de tom (ícone que 'salta')."""
    t = np.arange(int(SR * dur)) / SR
    f = 520 + 900 * (t / dur) ** 0.6
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-26 * t) * np.minimum(1, t * 600)


def tick(dur=0.05):
    """Estalo seco e agudo (letra/número que entra)."""
    t = np.arange(int(SR * dur)) / SR
    r = np.random.default_rng(5).standard_normal(len(t))
    return (sfx_din._lp(r, 0.5) - sfx_din._lp(r, 0.08)) * np.exp(-90 * t)


SONS = {"whoosh": (sfx_din.whoosh, 0.55), "impacto": (sfx_din.impacto, 0.8), "brilho": (sfx_din.brilho, 0.35),
        "sobe": (sfx_din.sobe, 0.4), "pop": (pop, 0.6), "tick": (tick, 0.35)}


def trilha(eventos, total, destino, volume=0.55):
    s = np.zeros(int(SR * (total + 1.5)))
    for tipo, t in eventos:
        fn, vol = SONS[tipo]
        x = fn()
        x = x / (np.abs(x).max() + 1e-9) * vol
        i = int(max(0.0, (t - len(x) / SR) if tipo == "sobe" else t) * SR)   # o 'sobe' termina em t
        x = x[:max(0, len(s) - i)]
        s[i:i + len(x)] += x
    s = np.clip(s[:int(SR * total)] * volume, -0.95, 0.95)
    est = np.repeat((s * 32767).astype(np.int16)[:, None], 2, axis=1)
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes(est.tobytes())
    return destino


if __name__ == "__main__":
    # teste: gera um wav de 1 s com todos os sons e confere duração e ausência de estouro
    import tempfile
    dest = Path(tempfile.gettempdir()) / "sfx_f4_teste.wav"
    trilha([(k, 0.1 + 0.15 * i) for i, k in enumerate(SONS)], 1.5, dest)
    with wave.open(str(dest)) as w:
        n, sr = w.getnframes(), w.getframerate()
        pico = np.abs(np.frombuffer(w.readframes(n), dtype=np.int16)).max() / 32767
    assert abs(n / sr - 1.5) < 0.01 and 0.05 < pico < 0.96, (n / sr, pico)
    print(f"teste ok: {n / sr:.2f} s, pico {pico:.2f}")
