"""TESTE B2 (17/11) — o Short do "nice try" com CORTE NOVO (decisão editorial), montado no DaVinci Resolve Studio por script.
Diferença para o agendado: começa no gancho, tira a enrolação ("dupla imbatível / foco"), webcam cheia na REAÇÃO do Bruno ao
"eu sou o Rito, gêmeo do Gomes", zoom seco no "eu falei bem?", deixa a pausa real antes da resposta e fecha no "nossa, obrigado".
Avulso: não altera o pipeline nem os Shorts agendados; cria/usa o projeto "BrunTosta_testes" no DaVinci (não toca nos outros).

Preparo (FFmpeg): sub-clipes do jogo (com a faixa de mistura) e da webcam a partir de 550 s; música da Biblioteca do YouTube com
ducking calculado; uma camada transparente (ProRes 4444) com legendas coloridas por voz, selos RITO/GOMES IA e o cartão de aula.
DaVinci: timeline 1080x1920 60 fps — V1 jogo, V2 webcam, V3 legendas; A1 falas (do jogo), A2 música; render H.264.
Uso (com o DaVinci aberto): .venv\\Scripts\\python.exe -X utf8 scripts\\teste_b2_davinci.py [--so-preparo] [--so-davinci]
"""
import importlib.util
import os
import sys
import time
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("ps", RAIZ / "scripts" / "producao_shorts_16-11.py")
ps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ps)

TMP = RAIZ / "trabalho" / "teste_b2_2026-11-17"
OUT = RAIZ / "saida" / "teste_b2_2026-11-17"
BASE = 550.0          # início dos sub-clipes (tempo da gravação)
FIM_SUB = 616.0
FPS = 60
MUSICA = "acao_Like_That__Anno_Domini_Beats.mp3"
TOPO = "OS GÊMEOS DE IA"

# (início, fim, layout, zoom extra da webcam, intenção) — tempos da gravação, cortados nas pausas entre palavras (Whisper)
SEGS = [
    (557.05, 564.60, "split", 1.00, "gancho"),        # "Não, você não pode falar que é IA… pra mim vocês são gêmeos"
    (567.30, 570.30, "cam",   1.00, "humor_punch"),   # Rito: "Entendido, parceiro. Eu sou o Rito, gêmeo do Gomes" → cara do Bruno
    (570.95, 576.15, "split", 1.00, "contexto"),      # Bruno pede a aula pra galera
    (595.90, 599.80, "split", 1.00, "aula"),          # "A dica é Nice Try = Boa Tentativa" (+ cartão)
    (600.00, 603.00, "cam",   1.00, "aula"),          # "Ó, Nice Try, Boa Tentativa"
    (603.00, 605.40, "cam",   1.50, "humor_punch"),   # ZOOM SECO: "Eu falei bem?" + pausa real
    (605.60, 608.60, "split", 1.00, "desfecho"),      # "Mandou muito bem, a pronúncia ficou perfeita"
    (608.60, 610.40, "cam",   1.00, "desfecho"),      # "Nossa, obrigado." — fecha no rosto
]
TILT_ESC = 0.5625   # medido em 17/11: no DaVinci 1 unidade de Tilt = 0,5625 px nesta timeline vertical
TILT_PUNCH = -130      # px (positivo = sobe a imagem)
MUS_GAIN = {"gancho": 0.06, "humor_punch": 0.0, "contexto": 0.06, "aula": 0.05, "desfecho": 0.13}


def preparar():
    TMP.mkdir(parents=True, exist_ok=True)
    ps.TMP = TMP
    d = FIM_SUB - BASE
    jogo, cam = TMP / "jogo_550.mov", TMP / "cam_550.mp4"
    if not jogo.exists():
        ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{BASE:.3f}", "-t", f"{d:.3f}", "-i", ps.REC,
                "-map", "0:v:0", "-map", "0:a:0", "-r", str(FPS), *ps.ENC, "-c:a", "pcm_s16le", "-ar", "48000", jogo])
    if not cam.exists():
        ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{BASE + ps.CAM_OFF:.3f}", "-t", f"{d:.3f}", "-i", ps.CAMV,
                "-map", "0:v:0", "-an", "-r", str(FPS), *ps.ENC, cam])

    segs, t = [], 0.0
    for a, b, modo, z, it in SEGS:
        segs.append({"a": a, "b": b, "modo": modo, "out": t, "int": it})
        t += b - a
    total = t

    def mapa(rec):
        return next((s["out"] + rec - s["a"] for s in segs if s["a"] <= rec <= s["b"]), None)

    # legendas (as curadas do longo), selos e cartão — numa camada transparente
    g, selos = ps.artes()
    falas = []
    for ini, fim, quem, texto in ps.LEGENDAS:
        for s in segs:
            x0, x1 = max(ini, s["a"]), min(fim, s["b"])
            if x1 - x0 < 0.4:
                continue
            palavras = texto.replace("\"", "").split()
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
            t0, dur = s["out"] + x0 - s["a"], x1 - x0
            for bl in blocos:
                dd = dur * len(" ".join(bl)) / max(1, n)
                falas.append((t0, t0 + dd, quem, " ".join(bl).upper()))
                t0 += dd
    falas.sort()
    fonte = ps.ImageFont.truetype(str(ps.FONTE_LEG), 150)
    L = ["[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\n",
         "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
         "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
         "Style: L,Impact,150,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,8,0,5,30,30,0,1",
         "Style: S,Impact,150,&H00000000,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,9,0,5,30,30,0,1",
         "Style: Topo,Anton,84,&H00FFFFFF,&H000000FF,&H00000000,&H96000000,0,0,0,0,100,100,2,0,3,16,0,8,0,0,46,1",
         "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for a, b, quem, txt in falas:
        larg = fonte.getlength(txt) + 16
        tam = 150 if larg <= 900 else int(150 * 900 / larg)
        an = r"{\fscx86\fscy86\t(0,80,\fscx100\fscy100)}"
        L.append(f"Dialogue: 0,{ps.ts(a)},{ps.ts(b)},S,,0,0,0,,{{\\pos(545,1472)\\fs{tam}\\blur9\\alpha&H1E&}}{an}{txt}")
        L.append(f"Dialogue: 1,{ps.ts(a)},{ps.ts(b)},L,,0,0,0,,{{\\pos(540,1460)\\fs{tam}\\c{ps.COR[quem]}}}{an}{txt}")
    L.append(f"Dialogue: 2,{ps.ts(0)},{ps.ts(3.2)},Topo,,0,0,0,,{{\\pos(540,60)\\an8\\fad(0,250)\\c&H3DE0FF&}}{TOPO}")
    (TMP / "textos.ass").write_text("\n".join(L) + "\n", encoding="utf-8")
    janelas = {"R": [], "G": []}
    for a, b, quem, _t in falas:
        if quem in janelas:
            j = janelas[quem]
            if j and a - j[-1][1] < 0.35:
                j[-1][1] = b
            else:
                j.append([a, b])
    cards = []
    for ini, fim, en, pt, nota in ps.AULAS:
        o = mapa(ini)
        if o is None:
            continue
        p, w = ps.card_aula(en, pt, nota, TMP / f"aula_{len(cards)}.png")
        cards.append((o, min(o + fim - ini + 0.6, total), p, w))
    pf_ = TMP / "fontes"
    pf_.mkdir(exist_ok=True)
    for src in (ps.FONTE, ps.FONTE_LEG):
        (pf_ / src.name).write_bytes(src.read_bytes())
    ins = ["-f", "lavfi", "-i", f"color=c=black@0.0:s=1080x1920:r={FPS}:d={total:.3f},format=rgba",
           "-loop", "1", "-t", f"{total:.3f}", "-i", g]
    fv = "[0:v][1:v]overlay=0:1400:format=auto[v0];"
    ult, idx = "v0", 2
    for k in ("R", "G"):
        if janelas[k]:
            ins += ["-loop", "1", "-t", f"{total:.3f}", "-i", selos[k]]
            en = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in janelas[k])
            fv += f"[{ult}][{idx}:v]overlay=330:1300:format=auto:enable='{en}'[v{idx}];"
            ult, idx = f"v{idx}", idx + 1
    cams = [(s["out"], s["out"] + s["b"] - s["a"]) for s in segs if s["modo"] == "cam"]
    na_cam = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in cams) or "0"
    for o, o1, p, w in cards:
        ins += ["-loop", "1", "-t", f"{total:.3f}", "-i", p]
        x = f"if(lt(t-{o:.2f},0.18),-{w}+({w}+{(1080 - w) // 2})*(t-{o:.2f})/0.18,{(1080 - w) // 2})"
        fv += f"[{ult}][{idx}:v]overlay=x='{x}':y='if({na_cam},190,800)':format=auto:eval=frame:enable='between(t,{o:.2f},{o1:.2f})'[v{idx}];"
        ult, idx = f"v{idx}", idx + 1
    ass = (TMP / "textos.ass").as_posix().replace(":", "\\:")
    fd = pf_.as_posix().replace(":", "\\:")
    fv += f"[{ult}]subtitles='{ass}':fontsdir='{fd}':alpha=1,format=yuva444p10le[v]"
    camada = TMP / "camada_textos.mov"
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ins, "-filter_complex", fv, "-map", "[v]", "-c:v", "prores_ks",
            "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-t", f"{total:.3f}", camada])

    # música com ducking pelas falas e volume-base pela intenção do trecho
    SR = ps.SR
    n = int(total * SR)
    dial = np.zeros(n, np.float64)
    for s in segs:
        x = ps.ler(ps.REC, "0:a:0", s["a"], s["b"] - s["a"]).mean(axis=1)
        i = int(s["out"] * SR)
        x = x[: n - i]
        dial[i:i + len(x)] += x
    mus = ps.ler(RAIZ / "assets" / "music" / MUSICA, "0:a:0", 20.0, total + 1)[:n]
    mus = np.pad(mus, ((0, n - len(mus)), (0, 0)))
    base = np.zeros(n)
    for s in segs:
        base[int(s["out"] * SR):int((s["out"] + s["b"] - s["a"]) * SR)] = MUS_GAIN[s["int"]]
    base = ps.media_movel(base, int(0.2 * SR))
    db = 20 * np.log10(np.sqrt(ps.media_movel(dial ** 2, int(0.05 * SR)) + 1e-12) + 1e-9)
    duck = ps.media_movel(1 - 0.6 * np.clip((db + 42) / 14, 0, 1), int(0.3 * SR))
    fade = np.minimum(1, np.minimum(np.arange(n) / (0.6 * SR), (n - np.arange(n)) / (1.0 * SR)))
    ps.gravar(TMP / "musica_ducking.wav", mus * (base * duck * fade)[:, None] * 2.2)
    print(f"preparo ok: {total:.2f} s, {len(falas)} blocos de legenda, {len(cards)} cartão(ões)")
    return segs, total


def resolve():
    os.environ.setdefault("RESOLVE_SCRIPT_API", r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting")
    os.environ.setdefault("RESOLVE_SCRIPT_LIB", r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll")
    sys.path.append(os.environ["RESOLVE_SCRIPT_API"] + r"\Modules")
    import DaVinciResolveScript as dvr
    r = dvr.scriptapp("Resolve")
    if not r:
        raise SystemExit("DaVinci não respondeu: ele está aberto com o External scripting em Local?")
    return r


def montar(segs, total):
    r = resolve()
    pm = r.GetProjectManager()
    proj = pm.LoadProject("BrunTosta_testes") or pm.CreateProject("BrunTosta_testes")
    if not proj:
        raise SystemExit("não consegui abrir/criar o projeto BrunTosta_testes")
    for k, v in (("timelineFrameRate", str(FPS)), ("timelinePlaybackFrameRate", str(FPS)),
                 ("timelineResolutionWidth", "1080"), ("timelineResolutionHeight", "1920"),
                 ("timelineInputResMismatchBehavior", "centerCrop")):
        proj.SetSetting(k, v)
    mp = proj.GetMediaPool()
    raiz = mp.GetRootFolder()
    pasta = next((f for f in raiz.GetSubFolderList() if f.GetName() == "B2_nice_try"), None) or mp.AddSubFolder(raiz, "B2_nice_try")
    mp.SetCurrentFolder(pasta)
    itens = {c.GetClipProperty("File Name"): c for c in pasta.GetClipList()}
    novos = [str(TMP / f) for f in ("jogo_550.mov", "cam_550.mp4", "camada_textos.mov", "musica_ducking.wav") if f not in itens]
    if novos:
        for c in mp.ImportMedia(novos) or []:
            itens[c.GetClipProperty("File Name")] = c
    jogo, cam, camada, musica = (itens[f] for f in ("jogo_550.mov", "cam_550.mp4", "camada_textos.mov", "musica_ducking.wav"))
    camada.SetClipProperty("Alpha mode", "Straight")

    nome = "B2_nice_try_" + time.strftime("%H%M%S")
    velhas = [proj.GetTimelineByIndex(i + 1) for i in range(proj.GetTimelineCount())]
    velhas = [t for t in velhas if t and t.GetName().startswith("B2_nice_try_")]
    if velhas:
        mp.DeleteTimelines(velhas)
    tl = mp.CreateEmptyTimeline(nome)
    proj.SetCurrentTimeline(tl)
    for _ in range(2):
        tl.AddTrack("video")
    tl.AddTrack("audio", "stereo")
    t0 = tl.GetStartFrame()
    f = lambda rec: int(round((rec - BASE) * FPS))
    clips = []
    for s in segs:
        a, b = f(s["a"]), f(s["b"])
        rec = t0 + int(round(s["out"] * FPS))
        z = next(x[3] for x in SEGS if x[0] == s["a"])
        if s["modo"] == "split":
            clips.append(({"mediaPoolItem": jogo, "startFrame": a, "endFrame": b - 1, "trackIndex": 1, "recordFrame": rec, "mediaType": 1}, "jogo_split", 1.0))
            clips.append(({"mediaPoolItem": cam, "startFrame": a, "endFrame": b - 1, "trackIndex": 2, "recordFrame": rec, "mediaType": 1}, "cam_split", 1.0))
        else:
            clips.append(({"mediaPoolItem": cam, "startFrame": a, "endFrame": b - 1, "trackIndex": 1, "recordFrame": rec, "mediaType": 1}, "cam_cheia", z))
        clips.append(({"mediaPoolItem": jogo, "startFrame": a, "endFrame": b - 1, "trackIndex": 1, "recordFrame": rec, "mediaType": 2}, "falas", 1.0))
    n_fr = int(round(total * FPS))
    clips.append(({"mediaPoolItem": camada, "startFrame": 0, "endFrame": n_fr - 1, "trackIndex": 3, "recordFrame": t0, "mediaType": 1}, "textos", 1.0))
    clips.append(({"mediaPoolItem": musica, "startFrame": 0, "endFrame": n_fr - 1, "trackIndex": 2, "recordFrame": t0, "mediaType": 2}, "musica", 1.0))

    feitos = 0
    for info, papel, z in clips:
        res = mp.AppendToTimeline([info])
        if not res:
            print("  FALHOU:", papel, info["recordFrame"] - t0)
            continue
        it = res[0]
        feitos += 1
        # transformações (timeline 1080x1920, fonte 1920x1080 centralizada sem redimensionar)
        if papel == "jogo_split":      # recorte 800x862 do jogo → 1080x1166 embaixo
            for k, v in (("CropLeft", 560), ("CropRight", 560), ("CropTop", 0), ("CropBottom", 218),
                         ("ZoomX", 1.35), ("ZoomY", 1.35), ("Pan", 0), ("Tilt", -524 / TILT_ESC)):
                it.SetProperty(k, v)
        elif papel == "cam_split":     # recorte 1200x838 da webcam → 1080x754 em cima
            for k, v in (("CropLeft", 360), ("CropRight", 360), ("CropTop", 121), ("CropBottom", 121),
                         ("ZoomX", 0.9), ("ZoomY", 0.9), ("Pan", 0), ("Tilt", 583 / TILT_ESC)):
                it.SetProperty(k, v)
        elif papel == "cam_cheia":     # faixa 608x1080 da webcam → tela cheia (x z no zoom seco, mirando o rosto)
            zz = 1.7778 * z
            for k, v in (("ZoomX", zz), ("ZoomY", zz), ("Pan", 0), ("Tilt", (TILT_PUNCH if z > 1 else 0) / TILT_ESC)):
                it.SetProperty(k, v)
    print(f"timeline {nome}: {feitos}/{len(clips)} clipes")
    return r, proj, tl, nome


def renderizar(r, proj, tl, nome):
    OUT.mkdir(parents=True, exist_ok=True)
    r.OpenPage("deliver")
    proj.SetCurrentTimeline(tl)
    fmt = proj.GetRenderCodecs("mp4") or {}
    codec = next((v for k, v in fmt.items() if "NVIDIA" in k and "264" in k), None) or next((v for k, v in fmt.items() if "264" in k), "H264")
    proj.SetCurrentRenderFormatAndCodec("mp4", codec)
    proj.SetRenderSettings({"SelectAllFrames": True, "TargetDir": str(OUT), "CustomName": "short_nice_try_B2",
                            "FormatWidth": 1080, "FormatHeight": 1920, "FrameRate": FPS, "ExportVideo": True, "ExportAudio": True,
                            "AudioCodec": "aac", "AudioBitDepth": 16, "AudioSampleRate": 48000})
    job = proj.AddRenderJob()
    if not job:
        raise SystemExit("o DaVinci recusou o job de render")
    proj.StartRendering([job], isInteractiveMode=False)
    while proj.IsRenderingInProgress():
        time.sleep(1)
    print("render:", proj.GetRenderJobStatus(job), "codec:", codec)
    proj.DeleteRenderJob(job)
    pm = r.GetProjectManager()
    pm.SaveProject()
    r.OpenPage("edit")
    # volume final do Short: -14 LUFS (o DaVinci renderiza a mistura como está; normalização no FFmpeg, vídeo copiado)
    bruto = OUT / "short_nice_try_B2.mp4"
    final = OUT / "short_nice_try_B2_final.mp4"
    rr = ps.run(["ffmpeg", "-hide_banner", "-i", bruto, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    import json as _j
    js = _j.loads(rr.stderr[rr.stderr.rfind("{"):rr.stderr.rfind("}") + 1])
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", bruto, "-map", "0:v", "-map", "0:a", "-c:v", "copy", "-af",
            f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
            f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true", "-ar", "48000", "-c:a", "aac", "-b:a", "256k",
            "-movflags", "+faststart", final])
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", final, "-vf", "scale=720:1280", "-c:v", "libx264", "-crf", "26",
            "-preset", "medium", "-c:a", "aac", "-b:a", "128k", OUT / "celular_short_nice_try_B2.mp4"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    segs, total = preparar()
    if "--so-preparo" not in sys.argv:
        r, proj, tl, nome = montar(segs, total)
        renderizar(r, proj, tl, nome)
