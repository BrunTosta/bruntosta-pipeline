"""Leitura de sinais reais para o motor editorial (F5, 14/11): vídeo (cópia leve 320x180 ou qualquer vídeo, reduzido na hora) e áudio
(faixa do microfone e mistura). SÓ LEITURA; nada é escrito além do que o chamador decidir guardar.
  estatisticas_video(video, ini, dur)  -> dict de séries a 10 por segundo: luma, escuro_centro, movimento, saturacao
  audio_db(video, ini, dur, mapa)      -> (dB RMS por 0,25 s, pico 0-1 por 0,25 s) da faixa pedida
"""
import subprocess

import cv2
import numpy as np

FPS = 10
LARG, ALT = 320, 180
SR = 16000
PASSO_AUDIO = 0.25
# centro do jogo medido em 1920x1080 ([380:1540] x [200:760]) reduzido para 320x180
Y0, Y1, X0, X1 = 33, 127, 63, 257


def estatisticas_video(video, ini, dur):
    """Séries por quadro (10 fps) de [ini, ini+dur]: luminância média, fração escura do centro (TAB), movimento, saturação média."""
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{max(0.0, ini):.3f}", "-i", str(video), "-t", f"{dur:.3f}",
           "-vf", f"fps={FPS},scale={LARG}:{ALT}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=LARG * ALT * 3 * 64)
    n = LARG * ALT * 3
    luma, escuro, mov, sat, anterior = [], [], [], [], None
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        f = np.frombuffer(b, dtype=np.uint8).reshape(ALT, LARG, 3)
        cinza = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        luma.append(float(cinza.mean()))
        escuro.append(float((hsv[Y0:Y1, X0:X1, 2] < 45).mean()))
        sat.append(float(hsv[..., 1].mean()))
        c16 = cinza.astype(np.int16)
        mov.append(0.0 if anterior is None else float(np.abs(c16 - anterior).mean()))
        anterior = c16
    p.stdout.close()
    p.wait()
    return {"luma": np.array(luma), "escuro_centro": np.array(escuro), "movimento": np.array(mov), "saturacao": np.array(sat), "passo": 1.0 / FPS}


def audio_db(video, ini, dur, mapa="0:a:1"):
    """(dB RMS, pico) por 0,25 s da faixa 'mapa' (0:a:1 = microfone do OBS, 0:a:0 = mistura). Vazio se a faixa não existe."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, ini):.3f}", "-i", str(video), "-t", f"{dur:.3f}", "-map", mapa,
                        "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    x = np.frombuffer(r.stdout, dtype="<f4")
    n = int(SR * PASSO_AUDIO)
    if r.returncode != 0 or len(x) < n:
        return np.array([]), np.array([])
    x = x[: len(x) // n * n].reshape(-1, n)
    return 20 * np.log10(np.sqrt((x ** 2).mean(axis=1)) + 1e-9), np.abs(x).max(axis=1)
