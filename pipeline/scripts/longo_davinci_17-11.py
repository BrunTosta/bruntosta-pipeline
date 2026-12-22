"""LONGO de 17/11 (Veigar mid 4/5/5, vitória, com a Rita) MONTADO NO DAVINCI RESOLVE STUDIO por script. Avulso; não publica.

Divisão de trabalho (honesta):
  - Código antes: roteiro (cenas escolhidas lendo a ficha da partida), cortes encaixados nas palavras do Whisper, e clipes do jogo
    com o borrado de privacidade (webcam embutida no jogo mostra o sofá; placar TAB mostra nicks) + faixa de mistura.
  - DaVinci: projeto/timeline 1920x1080 60 fps; V1 jogo (com ZOOM de 1,25x centrado no Veigar nas kills/mortes/reações),
    V2 webcam só com o rosto do Bruno (recortada no próprio DaVinci, canto inferior direito, por cima da webcam borrada),
    A1 falas, A2 música com ducking; render H.264 (NVIDIA) pelo DaVinci. A timeline fica no projeto pra ajuste manual.
  - FFmpeg depois: legendas por fala (cor por quem fala, selo da Rita), cartões de capítulo e -14 LUFS — o script do DaVinci
    não cria legenda estilizada nem mexe na mixagem final.
Uso (DaVinci aberto, External scripting = Local): .venv\\Scripts\\python.exe -X utf8 scripts\\longo_davinci_17-11.py
"""
import json
import os
import sys
import time
from pathlib import Path

import cv2
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import short_rift_pop as rp  # noqa: E402
import legenda_d  # noqa: E402
import short_rift_pop_v2 as v2  # noqa: E402

ps, V2 = rp.ps, rp.V2
FPS, SR = 60, 48000
REC, CAMV, PROJ = rp.REC, rp.CAMV, rp.PROJ
TMP = RAIZ / "trabalho" / "longo_davinci_2026-11-17"
OUT = RAIZ / "saida" / "longo_2026-11-17"
CAM_OFF_FR = -6                                   # webcam começa ~0,10 s antes (mesmo ajuste das outras gravações)
MUSICA = RAIZ / "assets" / "music" / "acao_Future_Rennaisance__Godmode.mp3"

# (título do capítulo ou None, [trechos da gravação]) — escolhidos lendo trabalho/<projeto>/teste_a/ficha_partida.txt
ROTEIRO = [
    (None, [(1925.9, 1931.3), (1941.2, 1955.2)]),                                    # abertura fria
    ("ANTES DA\nPARTIDA", [(6.0, 23.4), (53.8, 75.3), (145.0, 174.0), (183.6, 220.0)]),
    ("A RITA\nPROFESSORA", [(254.3, 296.3), (335.0, 351.5), (373.0, 412.5), (508.0, 532.0)]),
    ("ZED x\nDARIUS", [(572.0, 606.0), (681.0, 766.0), (793.5, 818.5), (874.9, 933.1)]),
    ("VIRANDO\nO JOGO", [(1053.0, 1060.0), (1087.0, 1140.0), (1151.0, 1180.0), (1318.0, 1345.0), (1441.0, 1460.0), (1654.0, 1696.0)]),
    ("O FINAL", [(1796.0, 1826.0), (1880.0, 1887.0), (1919.4, 1960.0), (1996.5, 2009.5)]),
]
GANCHO = "FALEI PRA IA QUE\nEU SOU FORTE…"
IMPACTOS = [514.3, 914.3, 1053.0, 1450.3, 1935.3, 1942.3]          # Riot (kills/mortes do Bruno) no tempo da gravação
REACOES = [(882.0, 884.2), (928.3, 932.6), (1925.9, 1931.0)]
LEGENDA = None            # "D" liga o estilo Kinetic + HUD (legenda_d.py); None = variável LEGENDA_ESTILO, senão a atual
EXCLUIR_FALAS = ("paciência está se esforçando", "casa brancada", "não emita", "não faz mais", "não faz diferença")


# ------------------------------------------------------------------ 1. trechos e clipes do jogo
def montar_trechos():
    ws = v2.palavras_rec()
    tr = []
    for cap, segs in ROTEIRO:
        for j, (a, b) in enumerate(v2.encaixar(segs, ws)):
            tr.append({"a": a, "b": b, "cap": cap if j == 0 else None})
    t = 0.0
    for s in tr:
        s["out"] = t
        t += s["b"] - s["a"]
    return tr, t


def clipe_jogo(s, i):
    dest = TMP / f"jogo_{i:02d}.mov"
    if dest.exists():
        return dest
    # 17/11: o placar (TAB) NÃO é borrado no longo — os nicks já aparecem em cima dos campeões o jogo todo, e o borrado
    # tomava minutos do vídeo. Só a webcam embutida (sofá) é borrada.
    en_tab = "0"
    bx, by, bw, bh = rp.BLUR_CAM_JOGO
    f = (f"[0:v]split[a][b];[b]crop={bw}:{bh}:{bx}:{by},boxblur=40:4,eq=brightness=-0.45:saturation=0.4[bl];[a][bl]overlay={bx}:{by}[g0];"
         f"[g0]split[g1][g2];[g2]boxblur=26:2,eq=brightness=-0.12[gb];[g1][gb]overlay=0:0:enable='{en_tab}',fps={FPS},format=yuv420p[v]")
    d = s["b"] - s["a"]
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{s['a']:.3f}", "-t", f"{d:.3f}", "-i", REC,
            "-filter_complex", f, "-map", "[v]", "-map", "0:a:0", *ps.ENC, "-c:a", "pcm_s16le", "-ar", str(SR), "-t", f"{d:.3f}", dest])
    return dest


def centro_veigar(t):
    cap = cv2.VideoCapture(str(REC))
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, fr = cap.read()
    cap.release()
    if ok:
        vd = V2._barras(fr)["verde"]
        if vd:
            return vd[0][0], vd[0][1] + 70
    return 960.0, 540.0


# ------------------------------------------------------------------ 2. legendas e cartões (ASS, queimadas depois do render)
def montar_ass(tr, total, dest):
    T = json.loads((RAIZ / "trabalho" / PROJ / "transcricao_medium.json").read_text(encoding="utf-8"))["segmentos"]
    lab = {round(x[0], 2): x[2] for x in json.loads((RAIZ / "trabalho" / PROJ / "legendas_auto.json").read_text(encoding="utf-8"))}

    def mapa(rec):
        return next((s["out"] + rec - s["a"] for s in tr if s["a"] <= rec <= s["b"]), None)

    falas, ws_d = [], []
    for sg in T:
        if any(x in sg["texto"].lower() for x in EXCLUIR_FALAS):
            continue
        q = lab.get(round(sg["inicio"], 2), "R")
        q = "R" if q in ("?", "J") else q
        ws = [(mapa(w0 + 0.01), w1 - w0, rp.CORRIGE.get(tx.strip().lower(), tx.strip())) for w0, w1, tx in sg["palavras"]]
        ws = [w for w in ws if w[0] is not None and w[2] not in ("-9.", "1")]
        ws_d += [{"a": o, "b": o + d, "q": q, "t": tx} for o, d, tx in ws if tx]
        linha, ini = [], None
        for o, d, tx in ws:                       # quebra em legendas de até ~38 caracteres ou pausa > 0,6 s
            if linha and (len(" ".join(x[2] for x in linha + [(o, d, tx)])) > 38 or o - (linha[-1][0] + linha[-1][1]) > 0.6):
                falas.append((linha[0][0], linha[-1][0] + linha[-1][1] + 0.25, q, " ".join(x[2] for x in linha)))
                linha = []
            linha.append((o, d, tx))
        if linha:
            falas.append((linha[0][0], linha[-1][0] + linha[-1][1] + 0.25, q, " ".join(x[2] for x in linha)))
    falas.sort()
    cor = {"B": "&H3DD2FF&", "R": "&HA34FFF&", "G": "&H2E9AFF&"}
    L = ["[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 2\nScaledBorderAndShadow: yes\n",
         "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
         "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
         "Style: Leg,Segoe UI Black,60,&H00FFFFFF,&H000000FF,&H00140C1E,&H96000000,0,0,0,0,100,100,0,0,1,6,3,2,80,460,60,1",
         "Style: Cap,Anton,170,&H00FFFFFF,&H000000FF,&H00140C1E,&HA0000000,0,0,0,0,100,100,3,0,1,10,6,5,60,60,0,1",
         "Style: Box,Segoe UI Black,40,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1",
         "Style: Chip,Segoe UI Black,44,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,3,0,1,0,0,4,0,0,0,1",
         "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    usar_d = legenda_d.ligado(LEGENDA)          # 21/11: estilo D (Kinetic + HUD) só quando ligado; padrão = legenda de sempre
    if usar_d:
        L.insert(2, legenda_d.STYLE)
        ws_d.sort(key=lambda w: w["a"])
        L += legenda_d.legendas(ws_d, "H", total)[0]
    for i, (a, b, q, tx) in enumerate(falas if not usar_d else []):
        b = min(b, falas[i + 1][0]) if i + 1 < len(falas) else b
        L.append(f"Dialogue: 1,{ps.ts(a)},{ps.ts(b)},Leg,,0,0,0,,{{\\c{cor[q]}\\fscx92\\fscy92\\t(0,90,\\fscx100\\fscy100)}}{tx.upper()}")
    rita = []
    for a, b, q, _ in (falas if not usar_d else []):   # no D a etiqueta HUD já diz quem fala
        if q == "R":
            if rita and a - rita[-1][1] < 1.0:
                rita[-1][1] = b
            else:
                rita.append([a, b])
    for a, b in rita:
        L.append(f"Dialogue: 3,{ps.ts(a)},{ps.ts(b)},Box,,0,0,0,,{{\\an7\\pos(40,40)\\1c&H2A1426&\\3c&HA34FFF&\\bord5\\shad0\\fad(120,150)\\p1}}"
                 f"m 50 0 l 400 0 b 428 0 450 22 450 50 b 450 78 428 100 400 100 l 50 100 b 22 100 0 78 0 50 b 0 22 22 0 50 0{{\\p0}}")
        L.append(f"Dialogue: 4,{ps.ts(a)},{ps.ts(b)},Chip,,0,0,0,,{{\\pos(78,90)\\c&HA34FFF&\\fad(120,150)}}● RITA · IA")
    for i, ln in enumerate(GANCHO.split("\n")):
        L.append(f"Dialogue: 5,{ps.ts(0.05 + 0.2 * i)},{ps.ts(2.6)},Cap,,0,0,0,,{{\\pos(960,{430 + 190 * i})\\fs150\\frz{-2 if i == 0 else 2}"
                 f"\\fscx180\\fscy180\\t(0,120,\\fscx95\\fscy95)\\t(120,200,\\fscx100\\fscy100)\\fad(0,250){'\\c&H3DE0FF&' if i else ''}}}{ln}")
    L.append(f"Dialogue: 4,{ps.ts(0)},{ps.ts(2.6)},Box,,0,0,0,,{{\\an7\\pos(0,0)\\1c&H000000&\\alpha&H70&\\bord0\\shad0\\fad(0,250)\\p1}}m 0 0 l 1920 0 1920 1080 0 1080{{\\p0}}")
    capitulos = [(0.0, "Abertura")]
    for s in tr:
        if s["cap"]:
            t0 = s["out"]
            capitulos.append((t0, s["cap"].replace("\n", " ").title()))
            L.append(f"Dialogue: 4,{ps.ts(t0)},{ps.ts(t0 + 1.9)},Box,,0,0,0,,{{\\an7\\pos(0,0)\\1c&H000000&\\alpha&H58&\\bord0\\shad0\\fad(80,250)\\p1}}m 0 0 l 1920 0 1920 1080 0 1080{{\\p0}}")
            for i, ln in enumerate(s["cap"].split("\n")):
                L.append(f"Dialogue: 5,{ps.ts(t0 + 0.08 * i)},{ps.ts(t0 + 1.9)},Cap,,0,0,0,,{{\\pos(960,{460 + 170 * i})\\frz{-2 if i == 0 else 2}"
                         f"\\fscx40\\fscy40\\t(0,140,\\fscx106\\fscy106)\\t(140,220,\\fscx100\\fscy100)\\fad(0,250){'\\c&H3DE0FF&' if i else ''}}}{ln}")
    dest.write_text("\n".join(L) + "\n", encoding="utf-8")
    return capitulos, falas


# ------------------------------------------------------------------ 3. DaVinci
def resolve():
    os.environ.setdefault("RESOLVE_SCRIPT_API", r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting")
    os.environ.setdefault("RESOLVE_SCRIPT_LIB", r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll")
    sys.path.append(os.environ["RESOLVE_SCRIPT_API"] + r"\Modules")
    import DaVinciResolveScript as dvr
    r = dvr.scriptapp("Resolve")
    if not r:
        raise SystemExit("DaVinci não respondeu (aberto? External scripting = Local?)")
    return r


def montar_davinci(tr, total, clipes, musica):
    r = resolve()
    pm = r.GetProjectManager()
    proj = pm.LoadProject("BrunTosta_longos") or pm.CreateProject("BrunTosta_longos")
    for k, v in (("timelineFrameRate", str(FPS)), ("timelinePlaybackFrameRate", str(FPS)),
                 ("timelineResolutionWidth", "1920"), ("timelineResolutionHeight", "1080")):
        proj.SetSetting(k, v)
    mp = proj.GetMediaPool()
    raiz = mp.GetRootFolder()
    pasta = next((f for f in raiz.GetSubFolderList() if f.GetName() == "longo_17-11"), None) or mp.AddSubFolder(raiz, "longo_17-11")
    mp.SetCurrentFolder(pasta)
    itens = {c.GetClipProperty("File Name"): c for c in pasta.GetClipList()}
    novos = [str(p) for p in clipes + [CAMV, musica] if p.name not in itens]
    if novos:
        for c in mp.ImportMedia(novos) or []:
            itens[c.GetClipProperty("File Name")] = c
    velhas = [proj.GetTimelineByIndex(i + 1) for i in range(proj.GetTimelineCount())]
    velhas = [t for t in velhas if t and t.GetName().startswith("longo_17-11_")]
    if velhas:
        mp.DeleteTimelines(velhas)
    nome = "longo_17-11_" + time.strftime("%H%M%S")
    tl = mp.CreateEmptyTimeline(nome)
    proj.SetCurrentTimeline(tl)
    tl.AddTrack("video")
    tl.AddTrack("audio", "stereo")
    t0 = tl.GetStartFrame()
    cam = itens[CAMV.name]
    ok, falhas = 0, 0
    x, y, w, h = rp.CAM_ROSTO
    for i, s in enumerate(tr):
        clip = itens[clipes[i].name]
        n = int(round((s["b"] - s["a"]) * FPS))
        rec0 = t0 + int(round(s["out"] * FPS))
        # sub-trechos com zoom (impactos e reações) — o resto em 1,0x
        cortes = sorted({0, n} | {int(round((ti - s["a"]) * FPS)) + d for ti in IMPACTOS if s["a"] <= ti <= s["b"] for d in (-30, 42)}
                        | {int(round((a - s["a"]) * FPS)) for a, b in REACOES if s["a"] <= a <= s["b"]}
                        | {int(round((min(b, s["b"]) - s["a"]) * FPS)) for a, b in REACOES if s["a"] <= a <= s["b"]})
        cortes = [c for c in cortes if 0 <= c <= n]
        for c0, c1 in zip(cortes, cortes[1:]):
            if c1 - c0 < 2:
                continue
            meio = s["a"] + (c0 + c1) / 2 / FPS
            zoom = 1.25 if (any(abs(meio - ti) < 0.8 for ti in IMPACTOS) or any(a <= meio <= b for a, b in REACOES)) else 1.0
            res = mp.AppendToTimeline([{"mediaPoolItem": clip, "startFrame": c0, "endFrame": c1 - 1, "trackIndex": 1,
                                        "recordFrame": rec0 + c0}])          # vídeo + áudio (A1 = falas)
            if not res:
                falhas += 1
                continue
            ok += 1
            if zoom > 1:
                cx, cy = centro_veigar(meio)
                lim_x, lim_y = 960 * (zoom - 1), 540 * (zoom - 1)
                vid = next(it for it in res if it.GetTrackTypeAndIndex()[0] == "video") if hasattr(res[0], "GetTrackTypeAndIndex") else res[0]
                vid.SetProperty("ZoomX", zoom)
                vid.SetProperty("ZoomY", zoom)
                vid.SetProperty("Pan", float(np.clip((960 - cx) * zoom, -lim_x, lim_x)))
                vid.SetProperty("Tilt", float(np.clip((cy - 540) * zoom, -lim_y, lim_y)))
        # webcam (V2): só o rosto, canto inferior direito, por cima da webcam borrada do jogo
        c_ini = int(round(s["a"] * FPS)) + CAM_OFF_FR
        res = mp.AppendToTimeline([{"mediaPoolItem": cam, "startFrame": c_ini, "endFrame": c_ini + n - 1, "trackIndex": 2,
                                    "recordFrame": rec0, "mediaType": 1}])
        if res:
            ok += 1
            it = res[0]
            for k, v in (("CropLeft", x), ("CropRight", 1920 - x - w), ("CropTop", y), ("CropBottom", 1080 - y - h),
                         ("ZoomX", 0.5), ("ZoomY", 0.5), ("Pan", PAN_CAM), ("Tilt", TILT_CAM)):
                it.SetProperty(k, v)
        else:
            falhas += 1
    res = mp.AppendToTimeline([{"mediaPoolItem": itens[musica.name], "startFrame": 0, "endFrame": int(total * FPS) - 1,
                                "trackIndex": 2, "recordFrame": t0, "mediaType": 2}])
    ok += bool(res)
    print(f"DaVinci: timeline {nome} com {ok} clipes ({falhas} falhas)")
    return r, proj, tl


# posição da webcam: centro do recorte (720, 450) * 0,5 → canto inferior direito (centro em 1712, 862)
PAN_CAM = 1712 - 960 - (720 - 960) * 0.5
TILT_CAM = -((862 - 540) - (450 - 540) * 0.5)


def renderizar(r, proj, tl):
    OUT.mkdir(parents=True, exist_ok=True)
    r.OpenPage("deliver")
    proj.SetCurrentTimeline(tl)
    fmt = proj.GetRenderCodecs("mp4") or {}
    codec = next((v for k, v in fmt.items() if "NVIDIA" in k and "264" in k), "H264")
    proj.SetCurrentRenderFormatAndCodec("mp4", codec)
    proj.SetRenderSettings({"SelectAllFrames": True, "TargetDir": str(TMP), "CustomName": "longo_davinci_bruto",
                            "FormatWidth": 1920, "FormatHeight": 1080, "FrameRate": FPS, "ExportVideo": True, "ExportAudio": True,
                            "AudioCodec": "aac", "AudioSampleRate": SR})
    job = proj.AddRenderJob()
    proj.StartRendering([job], isInteractiveMode=False)
    while proj.IsRenderingInProgress():
        time.sleep(2)
    st = proj.GetRenderJobStatus(job)
    proj.DeleteRenderJob(job)
    r.GetProjectManager().SaveProject()
    r.OpenPage("edit")
    print("render DaVinci:", st)
    return TMP / "longo_davinci_bruto.mp4"


# ------------------------------------------------------------------ 4. música (ducking) e acabamento
def faixa_musica(tr, total):
    dest = TMP / "musica_ducking.wav"
    n = int(total * SR)
    dial = np.zeros(n)
    for s in tr:
        x = ps.ler(REC, "0:a:0", s["a"], s["b"] - s["a"]).mean(axis=1)
        i = int(s["out"] * SR)
        x = x[: n - i]
        dial[i:i + len(x)] += x
    mus = ps.ler(MUSICA, "0:a:0", 0.0, 400.0)
    reps = int(np.ceil(n / len(mus))) + 1
    mus = np.concatenate([mus] * reps)[:n]
    base = np.full(n, 0.05)
    for s in tr:                                              # sobe nos cartões de capítulo e na abertura
        if s["cap"] or s["out"] == 0:
            i0 = int(s["out"] * SR)
            base[i0:i0 + int(2.4 * SR)] = 0.16
    def mapa(rec):
        return next((s["out"] + rec - s["a"] for s in tr if s["a"] <= rec <= s["b"]), None)
    for a, b in REACOES:
        o = mapa(a)
        if o is not None:
            base[int(o * SR):int((o + b - a + 0.3) * SR)] = 0.0
    base = ps.media_movel(base, int(0.3 * SR))
    db = 20 * np.log10(np.sqrt(ps.media_movel(dial ** 2, int(0.05 * SR)) + 1e-12) + 1e-9)
    duck = ps.media_movel(1 - 0.7 * np.clip((db + 42) / 14, 0, 1), int(0.3 * SR))
    fade = np.minimum(1, np.minimum(np.arange(n) / (0.5 * SR), (n - np.arange(n)) / (2.0 * SR)))
    sfx = v2.trilha_sfx([("whoosh", s["out"] - 0.25) for s in tr if s["cap"]] + [("thump", s["out"]) for s in tr if s["cap"]], total)
    ps.gravar(dest, mus * (base * duck * fade)[:, None] * 1.6 + sfx * 0.5)
    return dest


def acabar(bruto, total, capitulos):
    pf_ = TMP / "fontes"
    pf_.mkdir(exist_ok=True)
    for src in (RAIZ / "assets" / "fonts" / "Anton-Regular.ttf", Path("C:/Windows/Fonts/seguibl.ttf")):
        (pf_ / src.name).write_bytes(src.read_bytes())
    ass = (TMP / "legendas.ass").as_posix().replace(":", "\\:")
    fd = pf_.as_posix().replace(":", "\\:")
    r_ = ps.run(["ffmpeg", "-hide_banner", "-i", bruto, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    js = json.loads(r_.stderr[r_.stderr.rfind("{"):r_.stderr.rfind("}") + 1])
    final = OUT / "longo_veigar_rita_17-11.mp4"
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", bruto, "-vf", f"subtitles='{ass}':fontsdir='{fd}'", *ps.ENC,
            "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
                   f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true",
            "-ar", str(SR), "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", final])
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", final, "-vf", "scale=640:360", "-c:v", "libx264", "-crf", "33",
            "-preset", "medium", "-c:a", "aac", "-b:a", "96k", OUT / "celular_longo_17-11.mp4"])
    (OUT / "capitulos.txt").write_text("\n".join(f"{int(t // 60)}:{int(t % 60):02d} {c}" for t, c in capitulos) + "\n", encoding="utf-8")
    return final


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    TMP.mkdir(parents=True, exist_ok=True)
    tr, total = montar_trechos()
    print(f"roteiro: {len(tr)} trechos, {total / 60:.1f} min")
    clipes = [clipe_jogo(s, i) for i, s in enumerate(tr)]
    capitulos, falas = montar_ass(tr, total, TMP / "legendas.ass")
    musica = faixa_musica(tr, total)
    r, proj, tl = montar_davinci(tr, total, clipes, musica)
    bruto = renderizar(r, proj, tl)
    final = acabar(bruto, total, capitulos)
    print(f"pronto: {final.name} · {total / 60:.1f} min · {len(falas)} legendas · capítulos: {capitulos}")
