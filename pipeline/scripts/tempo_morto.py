"""Tempo morto de respawn (09/12, Codex + Bruno "pode fazer tudo"): acha trechos em que a tela está CINZA (morto
esperando renascer) E o Bruno/Rita não falam, e tira esses trechos dos segmentos do longo.
Regra (DIRETRIZES): respawn só fica se tiver fala, reação ou decisão; tela cinza calada sai (corte no silêncio).

Uso como módulo:
    import tempo_morto
    janelas = tempo_morto.mortos(video, segs)           # [(a, b), ...] em segundos da gravação
    segs2 = tempo_morto.aplicar(segs, janelas)          # segmentos com os buracos tirados
Linha de comando (só relatório, não muda nada):
    .venv\\Scripts\\python.exe -X utf8 scripts\\tempo_morto.py <gravacao.mp4> <segs.json>
Detecção: 2 quadros/s em 160x90; cinza = saturação média < SAT_MAX no centro da tela; fala = RMS do MICROFONE (0:a:1, com gate)
acima de FALA_DBFS (o mix 0:a:0 tem o jogo alto o tempo todo e não serve para achar fala). Janela mínima MIN_S; margem de MARGEM s fica antes e depois.
"""
import json
import subprocess
import sys

import numpy as np

SAT_MAX = 70        # saturação média (0–255) do centro: jogo vivo ~90–105, tela de morte ~50–60 (calibrado 09/12)
MIN_S = 3.0         # buraco mínimo para valer a pena cortar
MARGEM = 0.8        # deixa um respiro antes e depois do corte
FALA_DBFS = -40.0   # microfone com gate: calado fica < -60, fala fica entre -30 e -15 (calibrado 09/12)


def _saturacao(video, a, b, fps=2):
    w, h = 160, 90
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{a:.2f}", "-t", f"{b - a:.2f}", "-i", str(video), "-map", "0:v:0",
           "-vf", f"fps={fps},scale={w}:{h}",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    q = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(np.float32)
    q = q[:, 15:75, 30:130]                                    # centro: sem HUD, minimapa e webcam
    mx, mn = q.max(3), q.min(3)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1) * 255, 0).mean((1, 2))
    return a + np.arange(len(sat)) / fps, sat


def _fala(video, a, b, faixa="0:a:1"):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{a:.2f}", "-t", f"{b - a:.2f}", "-i", str(video), "-map", faixa,
           "-ac", "1", "-ar", "8000", "-f", "f32le", "-"]
    x = np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32)
    n = len(x) // 4000                                         # blocos de 0,5 s
    if n == 0:
        return np.array([]), np.array([], bool)
    rms = 20 * np.log10(np.sqrt((x[:n * 4000].reshape(n, 4000) ** 2).mean(1)) + 1e-6)
    return a + np.arange(n) * 0.5, rms > FALA_DBFS


def mortos(video, segs, faixa="0:a:1"):
    """Janelas (a, b) de tela cinza sem fala dentro dos segmentos."""
    saida = []
    for a, b in segs:
        ts, sat = _saturacao(video, a, b)
        tf, fala = _fala(video, a, b, faixa)
        if len(ts) == 0:
            continue
        falando = np.interp(ts, tf, fala.astype(float)) > 0.3 if len(tf) else np.zeros(len(ts), bool)
        morto = (sat < SAT_MAX) & ~falando
        i = 0
        while i < len(morto):
            if morto[i]:
                j = i
                while j + 1 < len(morto) and morto[j + 1]:
                    j += 1
                x0, x1 = ts[i] + MARGEM, ts[j] + 0.5 - MARGEM
                if x1 - x0 >= MIN_S:
                    saida.append((round(float(x0), 2), round(float(x1), 2)))
                i = j + 1
            else:
                i += 1
    return saida


def aplicar(segs, janelas, min_seg=1.5):
    """Tira as janelas dos segmentos; pedaços menores que min_seg somem."""
    out = []
    for a, b in segs:
        partes = [(a, b)]
        for x0, x1 in janelas:
            nova = []
            for p0, p1 in partes:
                if x1 <= p0 or x0 >= p1:
                    nova.append((p0, p1)); continue
                if x0 - p0 >= min_seg:
                    nova.append((p0, x0))
                if p1 - x1 >= min_seg:
                    nova.append((x1, p1))
            partes = nova
        out += partes
    return out


if __name__ == "__main__":
    video, segs = sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8"))
    j = mortos(video, segs)
    tot = sum(b - a for a, b in j)
    for a, b in j:
        print(f"  morto calado {a:8.1f}–{b:8.1f}  ({b - a:4.1f} s)")
    print(f"{len(j)} trechos, {tot:.1f} s a cortar de {sum(b - a for a, b in segs):.1f} s")
