"""Shorts da partida de 30/11 01:49 (Veigar mid 6/4/3, vitória por rendição aos 15:50). VERTICAL 1080x1920 60 fps (~20 Mbps).
Layout (a webcam embutida tem só 294x166, pequena demais para o topo do layout v3 sem borrar):
  - jogo grande no centro (recorte 900x1080 que acompanha a ação pelo movimento da tela, 1080x1296), fundo = o mesmo jogo
    ampliado e desfocado; faixa de cima com o gancho, faixa de baixo com chips e legenda;
  - rosto do Bruno num círculo dourado (estilo Rift Pop aprovado em 17/11), só o rosto;
  - chips só com dados oficiais (cliente do LoL) nos tempos lidos no HUD; fala do Bruno a 100%;
  - sem música (trilha licenciada não restaurada); som do jogo + voz + efeitos próprios (sons.py).
Uso: .venv\\Scripts\\python.exe -X utf8 trabalho\\producao_2026-11-30\\shorts.py double|final"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
PROJ = RAIZ / "trabalho" / "2026-11-30_01-49-46"
REC = RAIZ / "entrada" / "2026-11-30 01-49-46.mp4"
OUT = RAIZ / "saida" / "producao_2026-11-30"
sys.path.insert(0, str(RAIZ / "trabalho" / "amostras_2026-11-24" / "cartoes_animados"))
import sons  # noqa: E402
sys.path.insert(0, str(Path(__file__).parent))
import normaliza  # noqa: E402

FPS, SR = 60, 48000
CW, GY, GH = 900, 312, 1296            # recorte do jogo, topo e altura do jogo no vertical
ROSTO = (1310, 922, 150, 150)          # rosto dentro da webcam embutida (x, y, w, h na gravação)
RIOT_TELA = 56.9

SHORTS = {
    "double": {"nome": "short_veigar_double_dragao",
               "pedacos": [(844.0, 858.0), (864.3, 872.4)],
               "gancho": "DOUBLE KILL DE VEIGAR\\NNA LUTA DO DRAGÃO",
               "chips": [(851.0, "KILL NA SYNDRA"), (853.5, "DOUBLE KILL · NASUS"), (857.2, "DRAGÃO DA MONTANHA PRO TIME")],
               "fim": "VEIGAR NO MID OU NO BOT?\\NCOMENTA AÍ"},
    "final": {"nome": "short_veigar_rendicao",
              # 30/11 (Bruno aprovou "Pode cortar"): sem o recall/farm de 966,9–973,2 (crítica Gemini+Codex)
              "pedacos": [(959.0, 966.9), (973.2, 1011.9)],
              "gancho": "ELES SE RENDERAM\\NAOS 15 MINUTOS",
              "chips": [(960.9, "TORRE DO TOP DERRUBADA"), (962.5, "ASSISTÊNCIA · DR. MUNDO NO NASUS"),
                        (978.5, "KILL NO PYKE · 20 x 10"), (995.0, "KILL NO AATROX · 22 x 10"), (1010.0, "VITÓRIA · 15:50")],
              "fim": None},
}


def run(*a, cwd=None):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, a)], check=True, cwd=cwd)


def centros(a, b, passo=0.5):
    """Centro horizontal da ação: energia de movimento por coluna (HUD, minimapa e webcam fora), suavizada."""
    w, h = 480, 270
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.2f}", "-t", f"{b - a:.2f}", "-i", str(REC),
                          "-vf", f"fps={1 / passo * 2:.3f},scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    q = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    cx = []
    for i in range(0, len(q) - 1, 2):
        d = np.abs(q[i + 1] - q[i])
        d[int(h * 0.82):, :] = 0                      # barra de habilidades + webcam + minimapa
        d[:int(h * 0.06), :] = 0                      # placar do topo
        d[:, int(w * 0.88):] *= 0.2
        col = d.sum(0)
        cx.append(float((col * np.arange(w)).sum() / max(1.0, col.sum())) * 1920 / w if col.sum() > 50 else 960.0)
    cx = np.array(cx)
    k = np.ones(5) / 5
    cx = np.convolve(np.pad(cx, 2, mode="edge"), k, "valid")
    cx = 0.55 * cx + 0.45 * 960                        # puxa para o centro: menos balanço
    return np.clip(cx, CW / 2, 1920 - CW / 2)


def pedaco(a, b, i, pasta):
    cx = centros(a, b)
    tempos = np.arange(len(cx)) * 0.5
    passo = 1                          # o ffmpeg recusa expressão muito aninhada: no máximo ~36 pontos de controle
    while len(cx[::passo]) > 36:
        passo += 1
    cx, tempos = cx[::passo], tempos[::passo]
    dt = 0.5 * passo
    # expressão do x do recorte, interpolada linearmente entre os pontos
    expr = f"{cx[-1] - CW / 2:.0f}"
    for j in range(len(cx) - 2, -1, -1):
        x0, x1 = cx[j] - CW / 2, cx[j + 1] - CW / 2
        expr = f"if(lt(t,{tempos[j + 1]:.2f}),{x0:.0f}+({x1 - x0:.0f})*(t-{tempos[j]:.2f})/{dt},{expr})"
    mask = pasta / "circulo.png"
    if not mask.exists():
        im = Image.new("L", (300, 300), 0)
        ImageDraw.Draw(im).ellipse((0, 0, 299, 299), fill=255)
        im.save(mask)
        aro = Image.new("RGBA", (324, 324), (0, 0, 0, 0))
        ImageDraw.Draw(aro).ellipse((0, 0, 323, 323), outline=(255, 209, 102, 255), width=8)
        aro.save(pasta / "aro.png")
    rx, ry, rw, rh = ROSTO
    f = (f"[0:v]fps={FPS},setpts=PTS-STARTPTS,split=3[g][f][c];"
         f"[f]scale=-2:1920,crop=1080:1920,gblur=sigma=24,eq=brightness=-0.18[bg];"
         f"[g]split[g1][g2];[g2]crop=294:166:1263:914,boxblur=30:5[cb];[g1][cb]overlay=1263:914[gb];"   # webcam crua fora do recorte
         f"[gb]crop={CW}:1080:'{expr}':0,scale=1080:{GH}[jg];"
         f"[c]crop={rw}:{rh}:{rx}:{ry},scale=300:300,format=rgba[cr];[1:v]format=gray[mk];[cr][mk]alphamerge[ro];"
         f"[bg][jg]overlay=0:{GY}[b1];[b1][2:v]overlay=708:1534[b2];[b2][ro]overlay=720:1546,format=yuv420p[v]")
    dest = pasta / f"p{i}.mp4"
    n = int(round((b - a) * FPS))
    run("-ss", f"{a:.3f}", "-t", f"{b - a + 0.3:.3f}", "-i", REC, "-loop", "1", "-i", mask, "-loop", "1", "-i", pasta / "aro.png",
        "-an", "-filter_complex", f, "-map", "[v]", "-frames:v", n,
        "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "16", "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", str(FPS), dest)
    return dest, n / FPS


def hhmmss(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def main(chave):
    cfg = SHORTS[chave]
    pasta = AQUI / f"short_{chave}"
    if pasta.exists():
        shutil.rmtree(pasta)
    pasta.mkdir(parents=True)
    (pasta / "fonts").mkdir()
    shutil.copy("C:/Windows/Fonts/bahnschrift.ttf", pasta / "fonts" / "bahnschrift.ttf")
    OUT.mkdir(parents=True, exist_ok=True)
    partes, mapa, t = [], [], 0.0
    for i, (a, b) in enumerate(cfg["pedacos"]):
        arq, d = pedaco(a, b, i, pasta)
        partes.append(arq)
        mapa.append((a, b, t))
        t += d
    total = t
    (pasta / "lista.txt").write_text("".join(f"file '{p.as_posix()}'\n" for p in partes), encoding="utf-8")
    run("-f", "concat", "-safe", "0", "-i", pasta / "lista.txt", "-c", "copy", pasta / "video.mp4")

    def out(tr):
        for a, b, o in mapa:
            if a <= tr <= b:
                return o + tr - a
        return None

    # áudio: jogo + voz do Bruno com ganho nas janelas das falas + pops nos chips
    def faixa(k):
        bb = subprocess.run(["ffmpeg", "-v", "error", "-i", str(REC), "-map", f"0:a:{k}", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                            capture_output=True, check=True).stdout
        return np.frombuffer(bb, "<f4").reshape(-1, 2)
    jogo, mic = faixa(0), faixa(1)
    falas = json.loads((PROJ / "transcricao_medium.json").read_text(encoding="utf-8"))["segmentos"]
    n = int(total * SR) + SR
    mix = np.zeros((n, 2), np.float32)
    for a, b, o in mapa:
        i0, m = int(a * SR), int((b - a) * SR)
        seg = jogo[i0:i0 + m].copy() * 0.85
        for s in falas:
            if a - 0.2 <= s["inicio"] and s["fim"] <= b + 0.3:
                j0, j1 = int((s["inicio"] - 0.25 - a) * SR), int((s["fim"] + 0.3 - a) * SR)
                j0, j1 = max(0, j0), min(m, j1)
                v = mic[i0 + j0:i0 + j1]
                g = min(30.0, 0.5 / max(1e-4, np.abs(v).max()))
                seg[j0:j1] = seg[j0:j1] * 0.45 + v * g
        r = int(0.03 * SR)
        seg[:r] *= np.linspace(0, 1, r)[:, None]
        seg[-r:] *= np.linspace(1, 0, r)[:, None]
        mix[int(o * SR):int(o * SR) + len(seg)] += seg
    for tr, _ in cfg["chips"]:
        o = out(tr)
        if o is not None:
            s = sons.FX["pops"]() * 2.0
            i = int(o * SR)
            mix[i:i + len(s)] += np.stack([s, s], 1)[:n - i]
    s = sons.FX["whoosh"]() * 1.4
    mix[:len(s)] += np.stack([s, s], 1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-t", f"{total:.3f}",
                    str(pasta / "mix.wav")], input=np.clip(mix, -1, 1).astype("<f4").tobytes(), check=True)

    cab = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Gancho,Bahnschrift,82,&H0066D1FF,&H00FFFFFF,&H00140C1E,&H96000000,1,0,0,0,100,100,1,0,1,7,3,8,40,40,90,1
Style: Chip,Bahnschrift,52,&H0066D1FF,&H00FFFFFF,&H64140C1E,&H64140C1E,1,0,0,0,100,100,1,0,3,12,0,8,40,40,1640,1
Style: Fala,Bahnschrift,58,&H00FFFFFF,&H00FFFFFF,&H00140C1E,&H96000000,1,0,0,0,100,100,0,0,1,6,2,2,60,60,420,1
Style: Fim,Bahnschrift,70,&H00FFFFFF,&H00FFFFFF,&H00140C1E,&H96000000,1,0,0,0,100,100,1,0,1,7,3,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    fim_g = total - 2.7 if cfg["fim"] else total - 0.1
    L = [f"Dialogue: 0,{hhmmss(0.05)},{hhmmss(fim_g)},Gancho,,0,0,0,,{{\\fad(150,200)}}{cfg['gancho']}"]
    chips = [(out(tr), txt) for tr, txt in cfg["chips"] if out(tr) is not None]
    for k, (o, txt) in enumerate(chips):
        fim = min(o + 2.6, chips[k + 1][0] - 0.05) if k + 1 < len(chips) else min(total - 0.1, o + 3.0)
        L.append(f"Dialogue: 1,{hhmmss(o)},{hhmmss(fim)},Chip,,0,0,0,,{{\\fad(100,150)\\t(0,160,\\fscx112\\fscy112)\\t(160,320,\\fscx100\\fscy100)}}{txt}")
    for s in falas:
        o0 = out(s["inicio"])
        if o0 is not None and out(s["fim"]) is not None:
            L.append(f"Dialogue: 1,{hhmmss(o0)},{hhmmss(o0 + s['fim'] - s['inicio'] + 0.4)},Fala,,0,0,0,,{{\\fad(80,120)}}“{s['texto']}”")
    if cfg["fim"]:
        L.append(f"Dialogue: 2,{hhmmss(total - 2.6)},{hhmmss(total)},Gancho,,0,0,0,,{{\\fad(200,0)\\c&HFFFFFF&}}{cfg['fim']}")
    (pasta / "legendas.ass").write_text(cab + "\n".join(L) + "\n", encoding="utf-8")
    final = OUT / f"{cfg['nome']}.mp4"
    run("-i", "video.mp4", "-i", "mix.wav", "-filter_complex",
        "[0:v]subtitles=legendas.ass:fontsdir=fonts[v];[1:a]" + normaliza.filtro(pasta / "mix.wav") + "[a]",
        "-map", "[v]", "-map", "[a]", "-c:v", "h264_nvenc", "-preset", "p6", "-profile:v", "high", "-rc", "vbr", "-b:v", "20M",
        "-maxrate", "30M", "-bufsize", "40M", "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", str(FPS * 2),
        "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", final, cwd=pasta)
    (pasta / "mapa.json").write_text(json.dumps({"pedacos": mapa, "total": total}, indent=1), encoding="utf-8")
    print(final, f"{total:.1f} s")


if __name__ == "__main__":
    main(sys.argv[1])
