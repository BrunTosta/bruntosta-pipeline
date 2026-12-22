"""Conferência técnica do MASTER antes da prévia (resposta ao Boss/Bruno 14/12): resolução, fps, quadros repetidos
(60 fps real x duplicado), loudness e pico. Saída curta: uma linha por vídeo."""
import json, re, subprocess, sys
import numpy as np
def ficha(m):
    d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration",
                                   "-of", "json", m], capture_output=True, text=True).stdout)
    s = d["streams"][0]; a, b = s["r_frame_rate"].split("/"); return s["width"], s["height"], int(a) / int(b), float(d["format"]["duration"])
def repetidos(m, t, n=120):
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", m, "-frames:v", str(n), "-vf", "scale=320:180,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    q = np.frombuffer(b, np.uint8).reshape(-1, 180, 320).astype(np.int16)
    d = np.abs(np.diff(q, axis=0)).mean((1, 2)); return float((d < 0.05).mean())
def som(m):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", m, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]); P = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)[-1]); return I, P
for m in sys.argv[1:]:
    w, h, f, dur = ficha(m)
    rep = [repetidos(m, dur * k) for k in (0.25, 0.5, 0.75)]
    I, P = som(m)
    ok = w == 1920 and h == 1080 and abs(f - 60) < 0.01 and max(rep) < 0.2 and abs(I + 14) <= 1 and P <= -1.0
    print(f"{'OK ' if ok else 'FALHA'} {m.split('/')[-1]}: {w}x{h} {f:.0f} fps {dur/60:.1f} min | quadros repetidos {', '.join(f'{r:.0%}' for r in rep)} | {I:.1f} LUFS, pico {P:.1f} dBTP", flush=True)
