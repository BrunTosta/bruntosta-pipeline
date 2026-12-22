"""Efeitos sonoros dos Shorts dinâmicos (07/11), sintetizados aqui — sem direitos, sem downloads.

Suaves de propósito (pedido do Bruno: "efeitos especiais suaves, alguns efeitos sonoros"):
  whoosh   — corte entre trechos (ar filtrado, 0,35 s)
  impacto  — kill (grave curto + estalo, 0,45 s)
  brilho   — card / título a entrar (arpejo de sininhos mágicos, tema do Veigar)
  mestre   — o Mestre começa a falar (acorde mágico curto e baixo)
  sobe     — subida curta antes do lance do gancho (0,6 s)

trilha(eventos, total, destino) → um .wav estéreo 48 kHz com todos os efeitos já no sítio, para misturar por baixo.
"""
import wave

import numpy as np

SR = 48000


def _t(dur):
    return np.arange(int(SR * dur)) / SR


def _lp(x, a):
    """Passa-baixo de 1 polo (a entre 0 e 1, ou array)."""
    a = np.broadcast_to(np.asarray(a, dtype=float), x.shape)
    y, out = 0.0, np.empty_like(x)
    for i in range(len(x)):
        y += a[i] * (x[i] - y)
        out[i] = y
    return out


def whoosh(dur=0.35, semente=7):
    n = int(SR * dur)
    r = np.random.default_rng(semente).standard_normal(n)
    env = np.sin(np.linspace(0, np.pi, n)) ** 3
    s = _lp(r, np.linspace(0.03, 0.22, n)) - _lp(r, 0.01)  # banda que abre (ar a passar)
    return s * env * 0.9


def impacto(dur=0.45):
    t = _t(dur)
    f = 95 * np.exp(-6 * t) + 42           # grave que cai
    grave = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-9 * t)
    r = np.random.default_rng(3).standard_normal(len(t))
    estalo = _lp(r, 0.35) * np.exp(-60 * t) * 0.6
    return grave + estalo


def _sino(freq, dur, decai):
    t = _t(dur)
    return (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 2.01 * t)) * np.exp(-decai * t) \
        * np.minimum(1, t * 400)


def brilho(dur=0.9):
    s = np.zeros(int(SR * dur))
    for k, f in enumerate([1318.5, 1760.0, 2217.5, 2637.0]):  # mi-lá-dó#-mi (lá maior, brilhante)
        p = _sino(f, dur - k * 0.06, 7) * (0.55 - k * 0.08)
        i = int(k * 0.06 * SR)
        s[i:i + len(p)] += p
    return s


def mestre(dur=0.8):
    t = _t(dur)
    acorde = sum(np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 5 * t)) for f in (440.0, 554.4, 659.3, 880.0))
    env = np.minimum(1, t / 0.08) * np.exp(-4.5 * t)
    return acorde * env * 0.35


def sobe(dur=0.6):
    n = int(SR * dur)
    r = np.random.default_rng(11).standard_normal(n)
    env = np.linspace(0, 1, n) ** 2.5 * np.minimum(1, (n - np.arange(n)) / (0.03 * SR))
    tom = np.sin(2 * np.pi * np.cumsum(np.linspace(300, 1200, n)) / SR) * 0.25
    return (_lp(r, np.linspace(0.02, 0.3, n)) + tom) * env


SONS = {"whoosh": (whoosh, 0.30), "impacto": (impacto, 0.55), "brilho": (brilho, 0.22), "mestre": (mestre, 0.20),
        "sobe": (sobe, 0.22)}


def trilha(eventos, total, destino):
    """eventos: [(tipo, t_segundos_no_short)]. O 'sobe' acaba em t (antecipa o lance); os outros começam em t."""
    s = np.zeros(int(SR * (total + 1.5)))
    for tipo, t in eventos:
        fn, vol = SONS[tipo]
        x = fn()
        x = x / (np.abs(x).max() + 1e-9) * vol
        i = int(max(0.0, (t - len(x) / SR) if tipo == "sobe" else t) * SR)
        x = x[:max(0, len(s) - i)]
        s[i:i + len(x)] += x
    s = s[:int(SR * total)]
    s = np.clip(s, -0.95, 0.95)
    est = np.repeat((s * 32767).astype(np.int16)[:, None], 2, axis=1)
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes(est.tobytes())
    return destino
