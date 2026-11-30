"""Sting do mago (experiência F, 07/11): animação de 1,1 s do avatar do canal + som sintetizado no código (sem direitos).
Feito por nós com HyperFrames/GSAP — NÃO usa IA generativa nem a Higgsfield.

  pasta(pasta_kit, campeao)  → pasta pronta a renderizar (kit_hf.renderizar → card.webm 1080x1920 com alfa)
  som(destino)               → WAV estéreo 48 kHz: sopro ascendente + acorde de sinos (corte aos 0,3 s do sting)
Teste: .venv\\Scripts\\python.exe scripts\\sting_mago.py <pasta_de_saida>   (gera webm + wav + frame)
"""
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_hf  # noqa: E402

AVATAR = kit_hf.PASTA / "recursos" / "marca" / "avatar_final.png"
DUR, CORTE = 1.1, 0.30   # duração do sting; segundo em que a tela está tapada (corte do vídeo por baixo)


def pasta(pasta_kit, campeao="Veigar"):
    return kit_hf._montar(pasta_kit / "sting_mago", "sting_mago.html", {}, kit_hf.tema(campeao), [(AVATAR, "avatar.png")])


def som(destino, sr=48000):
    n = int(sr * DUR)
    t = np.arange(n) / sr
    rng = np.random.default_rng(7)
    # sopro: ruído filtrado que sobe e desce com as pálpebras
    ruido = rng.standard_normal(n)
    k = np.ones(40) / 40
    suave = np.convolve(ruido, k, mode="same")
    env = np.clip(t / 0.25, 0, 1) ** 2 * np.clip((0.95 - t) / 0.35, 0, 1)
    sopro = (ruido - suave) * 0.0 + suave * 2.2 * env * 0.5
    # varredura ascendente (magia a abrir)
    f = 300 + 1500 * (t / 0.5).clip(0, 1) ** 2
    fase = 2 * np.pi * np.cumsum(f) / sr
    varre = np.sin(fase) * np.clip(t / 0.05, 0, 1) * np.clip((0.55 - t) / 0.15, 0, 1) * 0.22
    # sinos: acorde menor (Lá menor com 9.ª) quando o mago salta aos ~0,3 s
    sino = np.zeros(n)
    for i, freq in enumerate([880.0, 1318.5, 1760.0, 2093.0]):
        t0 = 0.30 + i * 0.045
        tt = np.clip(t - t0, 0, None)
        sino += np.sin(2 * np.pi * freq * t) * np.exp(-tt * 7.0) * (t >= t0) * (0.17 if i < 3 else 0.10)
    # impacto grave suave no salto
    tt = np.clip(t - 0.28, 0, None)
    grave = np.sin(2 * np.pi * (110 - 40 * np.clip(tt / 0.3, 0, 1)) * tt) * np.exp(-tt * 9) * (t >= 0.28) * 0.5
    x = sopro + varre + sino + grave
    x *= np.clip((DUR - t) / 0.08, 0, 1)
    x = x / max(1e-9, np.abs(x).max()) * 0.75
    est = np.stack([x, np.roll(x, 40) * 0.95], axis=1)
    pcm = (est * 32767).astype("<i2")
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return destino


if __name__ == "__main__":
    import subprocess
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    w = kit_hf.renderizar([pasta(out)])[0]
    som(out / "sting.wav")
    for k, tt in enumerate([0.12, 0.3, 0.5, 0.75, 0.95]):
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-c:v", "libvpx-vp9", "-ss", str(tt), "-i", str(w),
                        "-frames:v", "1", str(out / f"frame_{k}.png")], check=True)
    print(w)
