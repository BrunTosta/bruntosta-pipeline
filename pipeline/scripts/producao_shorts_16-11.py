"""Shorts da gravação de 16/11 (Veigar com o Rito e o Gomes): edição à mão, cena por cena, na linguagem do Short do Rito de 15/11.
Por que à mão: estes momentos são de CONVERSA (sem kill no meio) e o short_v2 só monta lances de kill; além disso o detector de
TAB dele cortou a fala do Gomes ("what an incredible fight") por engano. NÃO altera o pipeline; não publica.

Layout 1080x1920:
- "split": webcam em cima (754 px) + jogo embaixo (corte central 1000x1080 da tela);
- "cam": webcam em tela cheia (só nas reações-chave);
- legendas Impact em CAIXA ALTA com sombra difusa, cor por voz (Bruno branco, Rito ciano, Gomes laranja) + selo com o nome da IA;
- "cartão de aula" EN → PT quando a frase é ensinada de verdade (o do Sylas diz que a tradução é da edição: o Rito não falou);
- música da Biblioteca de Áudio do YouTube bem baixa, abaixando nas falas; SFX do sfx_manager (pop no cartão, whoosh no corte p/ webcam).
Falas e textos: os mesmos do longo (scripts/producao_longo_16-11.py), conferidos na transcrição medium e no microfone.
Uso: .venv/Scripts/python.exe -X utf8 scripts/producao_shorts_16-11.py [1 2 3]
Saída: saida/shorts_2026-11-16/   Temporários: trabalho/shorts_2026-11-16/
"""
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import sfx_manager as SM  # noqa: E402

REC = RAIZ / "entrada" / "2026-11-16 02-23-53.mp4"
CAMV = RAIZ / "entrada" / "CAM_2026-11-16_02-23-53.mp4"
CAM_OFF = -0.10
OUT = RAIZ / "saida" / "shorts_2026-11-16"
TMP = RAIZ / "trabalho" / "shorts_2026-11-16"
FONTE = RAIZ / "assets" / "fonts" / "Anton-Regular.ttf"
FONTE_LEG = Path("C:/Windows/Fonts/impact.ttf")
SR, FPS = 48000, 60
ENC = ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "19", "-b:v", "0", "-maxrate", "25M", "-bufsize", "50M", "-pix_fmt", "yuv420p"]

# legendas e cartões de aula: os do longo (uma fonte só de verdade)
_src = (RAIZ / "scripts" / "producao_longo_16-11.py").read_text(encoding="utf-8")
_ns = {}
exec(_src[_src.index("LEGENDAS = ["):_src.index("# ------------------------------------------------------------------ cortes")], _ns)
LEGENDAS = _ns["LEGENDAS"]
AULAS = _ns["AULAS"]

SHORTS = {
    1: {"nome": "short_incredible_fight", "topo": "AULA DE INGLÊS NO RIFT", "musica": "acao_Getaway_Powder__DJ_Freedem.mp3",
        "segs": [(1343.0, 1347.0, "split"), (1356.6, 1361.5, "split"), (1361.5, 1368.6, "split"), (1368.6, 1373.0, "cam"),
                 (1385.8, 1389.7, "split"), (1396.0, 1407.8, "split"), (1422.3, 1431.6, "split")]},
    2: {"nome": "short_nice_try", "topo": "OS GÊMEOS DE IA", "musica": "acao_Like_That__Anno_Domini_Beats.mp3",
        "segs": [(557.1, 564.7, "split"), (567.3, 576.9, "split"), (577.4, 584.7, "split"), (595.9, 599.9, "split"),
                 (599.9, 604.7, "cam"), (605.6, 610.4, "split")]},
    3: {"nome": "short_criei_2_ias", "topo": "6 KILLS SEGUIDAS DE VEIGAR", "musica": "acao_Warzone__Anno_Domini_Beats.mp3",
        "segs": [(858.5, 869.2, "split"), (889.7, 895.8, "split"), (898.8, 913.3, "cam")]},
}
COR = {"B": "&HFFFFFF&", "R": "&HFFE500&", "G": "&H40A8FF&"}
SELO = {"R": ("RITO IA", (0, 229, 255)), "G": ("GOMES IA", (255, 168, 64))}


def run(cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode:
        raise RuntimeError(r.stderr[-2500:])
    return r


def ts(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


# ------------------------------------------------------------------ artes
def artes():
    TMP.mkdir(parents=True, exist_ok=True)
    g = TMP / "gradiente.png"
    if not g.exists():
        im = Image.new("RGBA", (1080, 520), (0, 0, 0, 0))
        px = im.load()
        for y in range(520):
            a = int(255 * 0.80 * (y / 519) ** 1.4)
            for x in range(1080):
                px[x, y] = (0, 0, 0, a)
        im.save(g)
    selos = {}
    for k, (txt, cor) in SELO.items():
        p = TMP / f"selo_{k}.png"
        im = Image.new("RGBA", (420, 80), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, 419, 79], 40, fill=(8, 16, 24, 230), outline=(*cor, 255), width=4)
        d.ellipse([24, 26, 52, 54], fill=(*cor, 255))
        d.text((70, 40), txt, font=ImageFont.truetype(str(FONTE), 46), fill=(*cor, 255), anchor="lm")
        im.save(p)
        selos[k] = p
    return g, selos


def card_aula(en, pt, nota, dest):
    fe, fp, fk = (ImageFont.truetype(str(FONTE), s) for s in (74, 58, 30))
    w = int(max(fe.getlength("EN  " + en), fp.getlength("PT  " + pt), 520) + 70)
    w = min(w, 1020)
    h = 230 + (40 if nota else 0)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 30, fill=(16, 8, 24, 232), outline=(255, 215, 61, 255), width=5)
    d.text((34, 20), "AULA DE INGLÊS NO RIFT", font=fk, fill=(255, 215, 111, 255))
    d.text((34, 62), "EN  " + en, font=fe, fill=(255, 224, 61, 255))
    d.text((34, 148), "PT  " + pt, font=fp, fill=(255, 255, 255, 255))
    if nota:
        d.text((34, 222), nota, font=fk, fill=(160, 164, 172, 255))
    im.save(dest)
    return dest, w


# ------------------------------------------------------------------ vídeo
def render_seg(a, b, modo, dest):
    if dest.exists():
        return dest
    d = b - a
    ins = ["-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", REC, "-ss", f"{a + CAM_OFF:.3f}", "-t", f"{d:.3f}", "-i", CAMV]
    if modo == "cam":
        f = f"[1:v]crop=608:1080:656:0,scale=1080:1920:flags=lanczos,fps={FPS},format=yuv420p[v]"
    else:
        f = (f"[1:v]crop=1200:838:360:120,scale=1080:754:flags=lanczos,fps={FPS}[c];"
             f"[0:v]crop=800:862:560:0,scale=1080:1166:flags=lanczos,fps={FPS}[j];"
             f"[c][j]vstack,drawbox=x=0:y=750:w=1080:h=8:color=0x8A4DFF@1:t=fill,format=yuv420p[v]")
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ins, "-filter_complex", f, "-map", "[v]", "-an", *ENC, "-t", f"{d:.3f}", dest])
    return dest


def ler(fonte, mapa, a, d):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{d:.3f}", "-i", str(fonte), "-map", mapa, "-ac", "2", "-ar", str(SR),
                        "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype="<f4").reshape(-1, 2).copy()


def gravar(dest, x):
    with wave.open(str(dest), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((np.clip(x, -0.98, 0.98) * 32767).astype(np.int16).tobytes())


def media_movel(x, n):
    c = np.cumsum(np.concatenate([[0.0], x]))
    i = np.arange(len(x))
    a, b = np.maximum(0, i - n // 2), np.minimum(len(x), i + n - n // 2)
    return (c[b] - c[a]) / (b - a)


# ------------------------------------------------------------------ um Short
def produzir(k):
    cfg = SHORTS[k]
    pasta = TMP / cfg["nome"]
    pasta.mkdir(parents=True, exist_ok=True)
    g, selos = artes()
    # linha do tempo
    segs, t = [], 0.0
    for a, b, modo in cfg["segs"]:
        segs.append({"a": a, "b": b, "modo": modo, "out": t})
        t += b - a
    total = t

    def mapa(rec):
        return next((s["out"] + rec - s["a"] for s in segs if s["a"] <= rec <= s["b"]), None)

    arquivos = [render_seg(s["a"], s["b"], s["modo"], pasta / f"s{i:02d}_{s['a']:.1f}_{s['modo']}.mp4") for i, s in enumerate(segs)]
    lista = pasta / "lista.txt"
    lista.write_text("".join(f"file '{p.as_posix()}'\n" for p in arquivos), encoding="utf-8")
    bruto = pasta / "video.mp4"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", bruto])

    # falas que caem no corte (cortadas nas bordas dos trechos), em blocos curtos para ler no celular
    falas = []
    for ini, fim, quem, texto in LEGENDAS:
        for s in segs:
            x0, x1 = max(ini, s["a"]), min(fim, s["b"])
            if x1 - x0 < 0.4:
                continue
            palavras = texto.replace("\"", "").split()
            # proporção do texto que cabe no pedaço visível
            p0, p1 = (x0 - ini) / (fim - ini), (x1 - ini) / (fim - ini)
            sub = palavras[int(round(p0 * len(palavras))):max(int(round(p0 * len(palavras))) + 1, int(round(p1 * len(palavras))))]
            blocos, atual = [], []
            for w in sub:
                if atual and len(" ".join(atual + [w])) > 16:
                    blocos.append(atual)
                    atual = []
                atual.append(w)
            if atual:
                blocos.append(atual)
            n = sum(len(" ".join(bl)) for bl in blocos)
            t0 = s["out"] + x0 - s["a"]
            dur = x1 - x0
            for bl in blocos:
                dd = dur * len(" ".join(bl)) / max(1, n)
                falas.append((t0, t0 + dd, quem, " ".join(bl).upper(), s["modo"]))
                t0 += dd
    falas.sort()

    # ASS
    fonte = ImageFont.truetype(str(FONTE_LEG), 150)
    L = ["[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\n",
         "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
         "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
         "Style: L,Impact,150,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,8,0,5,30,30,0,1",
         "Style: S,Impact,150,&H00000000,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,9,0,5,30,30,0,1",
         "Style: Topo,Anton,84,&H00FFFFFF,&H000000FF,&H00000000,&H96000000,0,0,0,0,100,100,2,0,3,16,0,8,0,0,46,1",
         "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    Y = 1460
    for a, b, quem, txt, modo in falas:
        larg = fonte.getlength(txt) + 16
        tam = 150 if larg <= 900 else int(150 * 900 / larg)
        an = r"{\fscx86\fscy86\t(0,80,\fscx100\fscy100)}"
        L.append(f"Dialogue: 0,{ts(a)},{ts(b)},S,,0,0,0,,{{\\pos(545,{Y + 12})\\fs{tam}\\blur9\\alpha&H1E&}}{an}{txt}")
        L.append(f"Dialogue: 1,{ts(a)},{ts(b)},L,,0,0,0,,{{\\pos(540,{Y})\\fs{tam}\\c{COR[quem]}}}{an}{txt}")
    L.append(f"Dialogue: 2,{ts(0)},{ts(3.2)},Topo,,0,0,0,,{{\\pos(540,60)\\an8\\fad(0,250)\\c&H3DE0FF&}}{cfg['topo']}")
    (pasta / "textos.ass").write_text("\n".join(L) + "\n", encoding="utf-8")

    # selos das IAs (por fala contínua) e cartões de aula
    janelas = {"R": [], "G": []}
    for a, b, quem, _t, _m in falas:
        if quem in janelas:
            j = janelas[quem]
            if j and a - j[-1][1] < 0.35:
                j[-1][1] = b
            else:
                j.append([a, b])
    cards = []
    for ini, fim, en, pt, nota in AULAS:
        o = mapa(ini)
        if o is None:
            continue
        seg = next(s for s in segs if s["a"] <= ini <= s["b"])
        o1 = min(o + fim - ini + 0.6, seg["out"] + seg["b"] - seg["a"]) if not any(s["a"] <= fim + 0.6 <= s["b"] for s in segs) else mapa(fim) + 0.6
        p, w = card_aula(en, pt, nota, pasta / f"aula_{len(cards)}.png")
        cards.append((o, o1, p, w))

    # áudio: faixa de mistura (todas as vozes + jogo) + música baixa com ducking + SFX
    n = int(total * SR)
    dial = np.zeros((n, 2), np.float32)
    for s in segs:
        x = ler(REC, "0:a:0", s["a"], s["b"] - s["a"])
        f = min(len(x), 600)
        x[:f] *= np.linspace(0, 1, f)[:, None]
        x[-f:] *= np.linspace(1, 0, f)[:, None]
        i = int(s["out"] * SR)
        x = x[: n - i]
        dial[i:i + len(x)] += x
    mus = ler(RAIZ / "assets" / "music" / cfg["musica"], "0:a:0", 20.0, total + 1)[:n]
    mus = np.pad(mus, ((0, n - len(mus)), (0, 0)))
    voz = np.sqrt(media_movel((dial.mean(axis=1) ** 2).astype(np.float64), int(0.05 * SR)) + 1e-12)
    db = 20 * np.log10(voz + 1e-9)
    duck = media_movel(1 - 0.75 * np.clip((db + 42) / 14, 0, 1), int(0.3 * SR))
    fade = np.minimum(1, np.minimum(np.arange(n) / (0.8 * SR), (n - np.arange(n)) / (1.2 * SR)))
    mus = mus * (0.09 * duck * fade)[:, None]
    linha = [("ON_CHAT_CARD_ENTER", o, {}) for o, *_ in cards]
    linha += [("ON_FULLCAM_CUT", s["out"], {}) for s in segs if s["modo"] == "cam"]
    sfx, rel = SM.build_sfx_audio_track(SM.eventos(linha), total, SR, volume_geral_db=-6.0)
    (pasta / "sfx_relatorio.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")
    bruto_a = pasta / "mix_bruto.wav"
    gravar(bruto_a, (dial + mus + sfx[:n]) * 0.85)
    r = run(["ffmpeg", "-hide_banner", "-i", bruto_a, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    js = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    final_a = pasta / "mix_final.wav"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", bruto_a, "-af",
         f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
         f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true", "-ar", str(SR), final_a])

    # montagem final
    pf_ = TMP / "fontes"
    pf_.mkdir(exist_ok=True)
    for src in (FONTE, FONTE_LEG):
        (pf_ / src.name).write_bytes(src.read_bytes())
    ins = ["-i", bruto, "-i", final_a, "-loop", "1", "-t", f"{total:.3f}", "-i", g]
    fv = "[0:v][2:v]overlay=0:1400[v0];"
    ult, idx = "v0", 3
    for k_, cor in (("R", None), ("G", None)):
        if janelas[k_]:
            ins += ["-loop", "1", "-t", f"{total:.3f}", "-i", selos[k_]]
            en = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in janelas[k_])
            fv += f"[{ult}][{idx}:v]overlay=330:1300:enable='{en}'[v{idx}];"
            ult, idx = f"v{idx}", idx + 1
    for o, o1, p, w in cards:
        ins += ["-loop", "1", "-t", f"{total:.3f}", "-i", p]
        x = f"if(lt(t-{o:.2f},0.18),-{w}+({w}+{(1080 - w) // 2})*(t-{o:.2f})/0.18,{(1080 - w) // 2})"
        cams = [(s["out"], s["out"] + s["b"] - s["a"]) for s in segs if s["modo"] == "cam"]
        na_cam = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in cams) or "0"
        y = f"if({na_cam},190,800)"     # na webcam cheia o cartão sobe (senão tampa o rosto)
        fv += f"[{ult}][{idx}:v]overlay=x='{x}':y='{y}':eval=frame:enable='between(t,{o:.2f},{o1:.2f})'[v{idx}];"
        ult, idx = f"v{idx}", idx + 1
    ass = (pasta / "textos.ass").as_posix().replace(":", "\\:")
    fd = pf_.as_posix().replace(":", "\\:")
    fv += f"[{ult}]subtitles='{ass}':fontsdir='{fd}'[v]"
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / f"{cfg['nome']}.mp4"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ins, "-filter_complex", fv, "-map", "[v]", "-map", "1:a", *ENC, "-r", str(FPS),
         "-c:a", "aac", "-b:a", "256k", "-t", f"{total:.3f}", "-movflags", "+faststart", dest])
    leve = OUT / f"celular_{cfg['nome']}.mp4"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", dest, "-vf", "scale=720:1280", "-c:v", "libx264", "-crf", "26",
         "-preset", "medium", "-c:a", "aac", "-b:a", "128k", leve])
    print(f"{dest.name}: {total:.1f} s, {len(falas)} blocos de legenda, {len(cards)} cartões", flush=True)
    return dest


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for k in [int(x) for x in sys.argv[1:]] or sorted(SHORTS):
        produzir(k)
