"""Amostra VERTICAL (26/11, teste pedido pelo Bruno a partir das referências de Shorts). Experimento, não é padrão.
Partida 3 (Veigar 11/7/9 V): luta final, kill no Blitzcrank (6318,6) + Akali (6327,8, double kill — Riot), "amassei todo mundo".
Layout: webcam (só o rosto, recorte 640x640 em 540,220 — o sofá fica fora) em cima, jogo com zoom embaixo,
frase fixa na costura, webcam em tela cheia na fala-chave, legenda palavra a palavra (Whisper na trilha mix)."""
import subprocess
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "scripts"))
REC = RAIZ / "entrada" / "2026-11-24 23-47-36.mp4"
CAM = RAIZ / "entrada" / "CAM_2026-11-24_23-47-36.mp4"
A, B = 6314.0, 6351.2           # janela na gravação (37 s)
FULL = (6334.0, 6338.8)         # "É isso aí, ô Gomes. Amassei todo mundo ali, pô."
KILLS = [(6318.6, "KILL NO BLITZCRANK"), (6327.8, "DOUBLE KILL")]
CIRC = (2.0, 17.0)              # luta (tempo do vídeo): jogo em tela cheia + webcam em círculo (26/11, teste pedido pelo Bruno)
AQUI = Path(__file__).parent
OUT = RAIZ / "saida" / "amostras_2026-11-24" / "AMOSTRA_VERTICAL_v3.mp4"


def ts(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def legendas():
    from whisper_gpu import carregar_modelo
    m = carregar_modelo("medium")
    y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", str(A), "-t", str(B - A), "-i", str(REC), "-map", "0:a:0",
                                      "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, "<f4")
    segs, _ = m.transcribe(y, language="pt", vad_filter=True, word_timestamps=True, condition_on_previous_text=False)
    ws = [(w.start, w.end, w.word.strip()) for s in segs for w in (s.words or []) if w.word.strip()]
    L = ["[Script Info]", "PlayResX: 1080", "PlayResY: 1920", "", "[V4+ Styles]",
         "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
         "Style: W,Segoe UI Black,92,&H00FFFFFF,&H00FFFFFF,&H00140C1E,&H96000000,1,0,0,0,100,100,0,0,1,7,3,2,60,60,330,1",
         "Style: T,Anton,96,&H004AD8FF,&H004AD8FF,&H00140C1E,&H00000000,0,0,0,0,100,100,0,0,1,8,0,5,40,40,0,1",
         "Style: K,Anton,120,&H004AD8FF,&H004AD8FF,&H00140C1E,&H00000000,0,0,0,0,100,100,0,0,1,9,4,5,40,40,0,1",
         "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    # palavra a palavra, em blocos de até 3 palavras, a palavra falada em amarelo
    blocos, cur = [], []
    for w in ws:
        if cur and (len(cur) >= 3 or w[0] - cur[-1][1] > 0.35):
            blocos.append(cur); cur = []
        cur.append(w)
    if cur:
        blocos.append(cur)
    for bl in blocos:
        for i, w in enumerate(bl):
            fim = bl[i + 1][0] if i + 1 < len(bl) else w[1] + 0.25
            txt = " ".join(("{\\c&H4AD8FF&}" + x[2].upper() + "{\\c&HFFFFFF&}") if j == i else x[2].upper() for j, x in enumerate(bl))
            L.append(f"Dialogue: 1,{ts(w[0])},{ts(fim)},W,,0,0,0,,{txt}")
    # frase fixa na costura (some na webcam cheia)
    a0, a1 = FULL[0] - A, FULL[1] - A
    L.append(f"Dialogue: 2,{ts(CIRC[0])},{ts(CIRC[1])},T,,0,0,0,,{{\\pos(540,112)\\an5\\fs88}}VEIGAR AMASSANDO NO FINAL")
    for x, y_ in ((0, CIRC[0]), (CIRC[1], a0), (a1, B - A)):
        L.append(f"Dialogue: 2,{ts(x)},{ts(y_)},T,,0,0,0,,{{\\pos(540,800)\\an5}}VEIGAR AMASSANDO NO FINAL")
    for t, txt in KILLS:   # chip de kill (tempo da Riot já com o atraso de 3 s da tela)
        L.append(f"Dialogue: 3,{ts(t - A)},{ts(t - A + 1.6)},K,,0,0,0,,{{\\pos(540,1180)\\an5\\fscx160\\fscy160\\t(0,140,\\fscx100\\fscy100)\\fad(0,200)}}{txt}")
    (AQUI / "vertical.ass").write_text("\n".join(L) + "\n", encoding="utf-8-sig")
    print(len(ws), "palavras")


def render():
    d = B - A
    # câmera solta no jogo: o recorte acompanha a luta (centros medidos nos quadros a cada 2,5 s)
    cx = [650, 760, 1560, 1250, 830, 750, 800, 760, 990, 820, 1200, 1180, 900, 700, 550, 550]
    W_ = 820                                         # recorte 797x900 (y 0–900: fora a webcam pequena e o HUD)
    xs = [min(max(c - W_ // 2, 0), 1920 - W_) for c in cx]
    expr = str(xs[-1])
    for i in range(len(xs) - 2, -1, -1):
        t0 = i * 2.5
        expr = f"if(lt(t,{t0 + 2.5}),{xs[i]}+({xs[i + 1] - xs[i]})*(t-{t0})/2.5,{expr})"
    # modo círculo: recorte estreito do jogo (540x850 → 1080x1700) que acompanha a mesma luta
    Wc = 540
    xc = [min(max(c - Wc // 2, 0), 1920 - Wc) for c in cx]
    exc = str(xc[-1])
    for i in range(len(xc) - 2, -1, -1):
        t0 = i * 2.5
        exc = f"if(lt(t,{t0 + 2.5}),{xc[i]}+({xc[i + 1] - xc[i]})*(t-{t0})/2.5,{exc})"
    from PIL import Image, ImageDraw
    m = Image.new("L", (380, 380), 0); ImageDraw.Draw(m).ellipse((0, 0, 379, 379), fill=255); m.save(AQUI / "mascara_circulo.png")
    ring = Image.new("RGBA", (396, 396), (0, 0, 0, 0)); ImageDraw.Draw(ring).ellipse((0, 0, 395, 395), outline=(255, 216, 74, 255), width=8)
    ring.save(AQUI / "anel_circulo.png")
    ass = (AQUI / "vertical.ass").as_posix().replace(":", "\\:")
    fd = (RAIZ / "assets" / "fonts").as_posix().replace(":", "\\:")
    f = (f"[0:v]crop={W_}:850:'{expr}':0,scale=1080:1120[game];"
         f"[0:v]crop={Wc}:850:'{exc}':0,scale=1080:1700,pad=1080:1920:0:220:color=0x0B0318[gcheio];"
         f"[1:v]split=3[c0][c1][c2];"
         f"[c2]crop=640:640:540:220,scale=380:380,format=rgba[cc];[2:v]format=gray,scale=380:380[mk];[cc][mk]alphamerge[circ];"
         f"[gcheio][circ]overlay=40:250[cm0];[cm0][3:v]overlay=32:242[cm];"
         f"[c0]crop=780:578:470:200,scale=1080:800[top];"
         f"[c1]crop=450:800:665:160,scale=1080:1920[full];"
         f"[top][game]vstack[st];"
         f"[st][cm]overlay=0:0:enable='between(t,{CIRC[0]},{CIRC[1]})'[s0];"
         f"[s0][full]overlay=0:0:enable='between(t,{FULL[0] - A:.2f},{FULL[1] - A:.2f})'[s1];"
         f"[s1]drawbox=x=0:y=794:w=1080:h=12:color=0xFFD84A:t=fill:enable='not(between(t,{FULL[0] - A:.2f},{FULL[1] - A:.2f})+between(t,{CIRC[0]},{CIRC[1]}))',"
         f"subtitles='{ass}':fontsdir='{fd}',fps=60,format=yuv420p[v];"
         f"[0:a]loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(A), "-t", str(d), "-i", str(REC), "-ss", str(A - 0.1), "-t", str(d), "-i", str(CAM),
                    "-loop", "1", "-t", str(d), "-i", str(AQUI / "mascara_circulo.png"), "-loop", "1", "-t", str(d), "-i", str(AQUI / "anel_circulo.png"),
                    "-filter_complex", f, "-map", "[v]", "-map", "[a]", "-c:v", "h264_nvenc", "-cq", "18", "-b:v", "20M",
                    "-c:a", "aac", "-b:a", "256k", "-ar", "48000", str(OUT)], check=True)
    print(OUT)


if __name__ == "__main__":
    legendas()
    render()
