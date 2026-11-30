"""LONGO de 19/11: Miss Fortune ADC 18/6/8 (vitória, quadra kill), com a Rita e o Gomes. Pedido do Bruno em 20/11: "Sim, monta".
Regras novas de ritmo (19/11) via trabalho/<proj>/ritmo_j3.json (scripts/ritmo_dia.py):
  100% em toda fala e em kill/luta/objetivo · time lapse 300/400/500% só no silêncio (jogo mudo + trilha leve) ·
  carregamento/tela cinza cortados · abertura fria com o momento mais caótico (a quadra kill) · fecha no nexus + veredito.
Divisão de trabalho:
  - Python/FFmpeg: cópia do jogo com a webcam embutida borrada (privacidade), roteiro com capítulos, transcrição revisada
    (microfone do Bruno + mix para Rita/Gomes), mixagem (voz 100%, trilha no time lapse, ducking) e legendas ASS.
  - DaVinci Resolve Studio: timeline 1920x1080 60 fps, V1 jogo com as velocidades reais (SetSpeed), V2 webcam só do rosto,
    render H.264 NVIDIA. A timeline fica no projeto BrunTosta_19-11 para ajuste manual.
Uso (DaVinci aberto): .venv\\Scripts\\python.exe -X utf8 scripts\\longo_dia_19-11.py      (não publica)
"""
import importlib
import json
import sys
import time
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import short_rift_pop as rp  # noqa: E402
import short_rift_pop_v2 as v2  # noqa: E402
import short_dia as sd  # noqa: E402
ld = importlib.import_module("longo_davinci_17-11")
rl = importlib.import_module("ritmo_live_18-11")

ps = rp.ps
FPS, SR = 60, 48000
PROJ = "2026-11-19_18-45-35"
REC = RAIZ / "entrada" / "2026-11-19 18-45-35.mp4"
CAM = RAIZ / "entrada" / "CAM_2026-11-19_18-45-35.mp4"
CAM_ROSTO = (780, 260, 720, 720)
TMP = RAIZ / "trabalho" / "longo_2026-11-19"
OUT = RAIZ / "saida" / "longo_2026-11-19"
MUSICA = RAIZ / "assets" / "music" / "live" / "hiphop_Funk_It_-_Dyalla.mp3"   # Biblioteca de Áudio do YouTube, sem atribuição
G0 = 18 * 3600 + 45 * 60 + 35


def rel(h):                      # "19:54:44" → segundo da gravação
    a, b, c = (int(x) for x in h.split(":"))
    return a * 3600 + b * 60 + c - G0


ABERTURA = (rel("19:54:43"), rel("19:54:52"))       # quadra kill + "Caralho, mano, foi quadra kill isso?"
GANCHO = "4 KILLS, 1 CORTE…\nE A IA DELIRANDO"
CAPITULOS = [("19:27:44", "RITA E GOMES\nEM INGLÊS"), ("19:29:40", "A ROTA CONTRA\nA ASHE"), ("19:33:14", "DOUBLE KILL\nNO BOT"),
             ("19:38:58", "TÁ DELIRANDO,\nRITA?"), ("19:46:08", "PROTAGONIZANDO"), ("19:54:26", "O FINAL")]
CORRIGE = [("19:48:09", "19:48:21", "R", "Editor, clip those last four kills, please. C-L-I-P.")]
JOGO, NOME = 3, "longo_mf_quadra_19-11"
# 21/11: outra partida = arquivo de configuração (LONGO_CFG=<json>); sem ele, tudo fica como no longo de 19/11.
import os as _os  # noqa: E402
if _os.environ.get("LONGO_CFG"):
    _c = json.loads(Path(_os.environ["LONGO_CFG"]).read_text(encoding="utf-8"))
    PROJ, JOGO, NOME = _c["proj"], int(_c["jogo"]), _c["nome"]
    REC, CAM = RAIZ / _c["rec"], RAIZ / _c["cam"]
    TMP, OUT = RAIZ / _c["tmp"], RAIZ / _c["out"]
    _h = [int(x) for x in _c["inicio_gravacao_relogio"].split(":")]
    G0 = _h[0] * 3600 + _h[1] * 60 + _h[2]
    ABERTURA = (rel(_c["abertura"][0]), rel(_c["abertura"][1]))
    GANCHO = _c["gancho"]
    CAPITULOS = [tuple(x) for x in _c["capitulos"]]
    CORRIGE = [tuple(x) for x in _c.get("corrige", [])]
    BORRAR = _c.get("borrar", [])      # 22/11: retângulos borrados por intervalo da gravação (nicks em telas pós-jogo)
    if _c.get("musica"):
        MUSICA = RAIZ / _c["musica"]
    if _c.get("legenda"):                     # 21/11: "legenda": "D" liga o estilo Kinetic + HUD (legenda_d.py)
        ld.LEGENDA = _c["legenda"]
    if _c.get("ritmo"):                       # 22/11: corte editorial (scripts/corte_editorial.py) no lugar do mapa inteiro
        RITMO_ARQ = RAIZ / _c["ritmo"]
    if _c.get("riot_atraso_s"):               # 22/11: adianta os efeitos da Riot (medido na tela: kill/first blood ~3 s antes)
        RIOT_ATRASO_S = float(_c["riot_atraso_s"])


def roteiro():
    arq = globals().get("RITMO_ARQ") or RAIZ / "trabalho" / PROJ / f"ritmo_j{JOGO}.json"
    m = json.loads(Path(arq).read_text(encoding="utf-8"))
    segs = [(ABERTURA[0], ABERTURA[1], 100, None)]
    caps = sorted((rel(h), t) for h, t in CAPITULOS)
    for s in m["segmentos"]:
        if s["modo"] == "corte":
            continue
        a, b, vel = s["a"], s["b"], s["vel"]
        pontos = [(c, t) for c, t in caps if a + 0.6 < c < b]
        ini = a
        cap_ini = next((t for c, t in caps if abs(c - a) < 0.6), None)
        for c, t in pontos:
            segs.append((ini, c, vel, cap_ini))
            ini, cap_ini = c, t
        segs.append((ini, b, vel, cap_ini))
    tr, fr = [], 0
    for a, b, vel, cap in segs:
        n = int(round((round(b * FPS) - round(a * FPS)) * 100 / vel))
        if n < 2:
            continue
        tr.append({"a": a, "b": b, "vel": vel, "cap": cap, "out": fr / FPS, "n": n})
        fr += n
    return tr, fr / FPS


def fala_a_100(tr, min_palavras=3):
    """22/11: time lapse só no silêncio. O ritmo vem de sinais que não ouvem o microfone do Bruno; aqui, com a transcrição
    revisada (microfone + Rita/Gomes), todo trecho acelerado com fala (>= min_palavras) volta a 100%. Replay (<100) fica."""
    tx = RAIZ / "trabalho" / ld.PROJ / "transcricao_medium.json"
    ws = [w for s in json.loads(tx.read_text(encoding="utf-8"))["segmentos"] for w in s["palavras"]]
    novo, fr, voltou = [], 0, []
    for i, s in enumerate(tr):
        s = dict(s)
        if i and s["vel"] > 100:
            fala = [w for w in ws if s["a"] <= (w[0] + w[1]) / 2 <= s["b"]]
            if len(fala) >= min_palavras:
                voltou.append((round(s["a"], 1), round(s["b"], 1), s["vel"], "".join(w[2] for w in fala)[:60]))
                s["vel"] = 100
                s["n"] = int(round((round(s["b"] * FPS) - round(s["a"] * FPS))))
        s["out"] = fr / FPS
        fr += s["n"]
        novo.append(s)
    for v in voltou:
        print(f"  time lapse com fala → 100%: {v}")
    return novo, fr / FPS


def copia_jogo(a, b):
    """Gravação com a webcam embutida só DESFOCADA, sem escurecer (Bruno 20/11: "Só desfocar"; o sofá aparece nela). O TAB não é borrado no longo (decisão de 17/11)."""
    dest = TMP / "jogo_desfocado.mp4"
    if dest.exists():
        return dest
    bx, by, bw, bh = rp.BLUR_CAM_JOGO
    f = f"[0:v]split[a][b];[b]crop={bw}:{bh}:{bx}:{by},boxblur=45:5[bl];[a][bl]overlay={bx}:{by},format=yuv420p[v]"
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", REC,
            "-filter_complex", f, "-map", "[v]", "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "17", "-r", str(FPS), dest])
    return dest


def mixagem(tr, total):
    n = int(total * SR) + SR
    dial = np.zeros((n, 2), np.float32)
    lapso = np.zeros(n, bool)
    for s in tr:
        i = int(s["out"] * SR)
        if s["vel"] == 100:
            x = ps.ler(REC, "0:a:0", s["a"], s["b"] - s["a"])
            f = min(len(x), 480)
            x[:f] *= np.linspace(0, 1, f)[:, None]
            x[-f:] *= np.linspace(1, 0, f)[:, None]
            x = x[: n - i]
            dial[i:i + len(x)] += x
        else:
            lapso[i:i + int(s["n"] / FPS * SR)] = True
    mus = ps.ler(MUSICA, "0:a:0", 0.0, 600.0)
    mus = np.concatenate([mus] * (int(np.ceil(n / len(mus))) + 1))[:n]
    base = np.where(lapso, 0.42, 0.05)                          # time lapse: jogo mudo, trilha leve no lugar
    for s in tr:
        if s["cap"] or s["out"] == 0:
            i0 = int(s["out"] * SR)
            base[i0:i0 + int(2.2 * SR)] = np.maximum(base[i0:i0 + int(2.2 * SR)], 0.18)
    base = ps.media_movel(base, int(0.35 * SR))
    db = 20 * np.log10(np.sqrt(ps.media_movel((dial.mean(axis=1) ** 2).astype(np.float64), int(0.05 * SR)) + 1e-12) + 1e-9)
    duck = ps.media_movel(1 - 0.7 * np.clip((db + 42) / 14, 0, 1), int(0.3 * SR))   # voz sempre por cima
    fade = np.minimum(1, np.minimum(np.arange(n) / (0.5 * SR), (n - np.arange(n)) / (2.5 * SR)))
    sfx = v2.trilha_sfx([("whoosh", s["out"] - 0.25) for s in tr if s["cap"]] + [("thump", s["out"]) for s in tr if s["cap"]], total + 1)
    sfx = np.pad(sfx, ((0, max(0, n - len(sfx))), (0, 0)))[:n]
    dest = TMP / "mix.wav"
    ps.gravar(dest, (dial + mus * (base * duck * fade)[:, None] * 1.5 + sfx * 0.5)[: int(total * SR)])
    return dest


def davinci(tr, jogo, a0):
    r = rl.resolve()
    pm = r.GetProjectManager()
    proj = pm.LoadProject("BrunTosta_19-11") or pm.CreateProject("BrunTosta_19-11")
    for k, v in (("timelineFrameRate", str(FPS)), ("timelinePlaybackFrameRate", str(FPS)),
                 ("timelineResolutionWidth", "1920"), ("timelineResolutionHeight", "1080")):
        proj.SetSetting(k, v)
    mp = proj.GetMediaPool()
    itens = {c.GetClipProperty("File Name"): c for c in mp.GetRootFolder().GetClipList()}
    novos = [str(p) for p in (jogo, CAM) if p.name not in itens]
    if novos:
        for c in mp.ImportMedia(novos) or []:
            itens[c.GetClipProperty("File Name")] = c
    tl = rl.timeline_nova(proj, mp, "longo_MF_18-6-8")
    t0 = tl.GetStartFrame()
    x, y, w, h = CAM_ROSTO
    rec, falhas = t0, 0
    for s in tr:
        f0, f1 = int(round((s["a"] - a0) * FPS)), int(round((s["b"] - a0) * FPS))
        c0, c1 = int(round(s["a"] * FPS)) - 6, int(round(s["b"] * FPS)) - 6
        res = mp.AppendToTimeline([{"mediaPoolItem": itens[jogo.name], "startFrame": f0, "endFrame": f1, "trackIndex": 1,
                                    "recordFrame": rec, "mediaType": 1}])
        # 20/11 (Bruno): "só a original" → sem a webcam recortada em V2; fica só a webcam que já vem na gravação do jogo
        resc = None
        if not res:
            falhas += 1
        for it in (res or []) + (resc or []):
            if s["vel"] != 100:
                it.SetSpeed({"Percentage": float(s["vel"]), "RippleTimeline": True})
            it.SetClipColor("Green" if s["vel"] == 100 else "Blue")
        for it in resc or []:
            for k, v in (("CropLeft", x), ("CropRight", 1920 - x - w), ("CropTop", y), ("CropBottom", 1080 - y - h),
                         ("ZoomX", 0.5), ("ZoomY", 0.5), ("Pan", 1712 - 960 - (x + w / 2 - 960) * 0.5),
                         ("Tilt", -((862 - 540) - (y + h / 2 - 540) * 0.5))):
                it.SetProperty(k, v)
        if s["cap"]:
            tl.AddMarker(rec - t0, "Yellow", s["cap"].replace("\n", " "), "", 1)
        elif s["vel"] != 100:
            tl.AddMarker(rec - t0, "Blue", f"TIME LAPSE {s['vel']}%", "", 1)
        rec += s["n"]
    print(f"DaVinci: longo_MF_18-6-8 · {len(tr)} trechos ({falhas} falhas) · {(rec - t0) / FPS / 60:.2f} min")
    r.OpenPage("deliver")
    fmt = proj.GetRenderCodecs("mp4") or {}
    codec = next((v for k, v in fmt.items() if "NVIDIA" in k and "264" in k), "H264")
    proj.SetCurrentRenderFormatAndCodec("mp4", codec)
    proj.SetRenderSettings({"SelectAllFrames": True, "TargetDir": str(TMP), "CustomName": "longo_bruto",
                            "FormatWidth": 1920, "FormatHeight": 1080, "FrameRate": FPS, "ExportVideo": True, "ExportAudio": False})
    job = proj.AddRenderJob()
    proj.StartRendering([job], isInteractiveMode=False)
    while proj.IsRenderingInProgress():
        time.sleep(3)
    print("render DaVinci:", proj.GetRenderJobStatus(job))
    proj.DeleteRenderJob(job)
    r.OpenPage("edit")
    pm.SaveProject()
    return TMP / "longo_bruto.mp4"


def montar_ffmpeg(tr):
    """Sem DaVinci (Bruno 20/11: 'não vamos mais usar o DaVinci', licença venceu). Cada trecho sai da gravação ORIGINAL
    (webcam do jogo como foi gravada) com a velocidade certa e o nº exato de quadros do roteiro; depois junta sem reencodar."""
    pasta = TMP / "trechos"
    pasta.mkdir(exist_ok=True)
    lista = []
    for i, s in enumerate(tr):
        dest = pasta / f"t{i:03d}.mp4"
        if not dest.exists():
            k = 100.0 / s["vel"]
            vf = f"setpts=(PTS-STARTPTS)*{k:.6f},fps={FPS},format=yuv420p"
            # 22/11 (privacidade): cfg "borrar" = [[rec_a, rec_b, [[x, y, w, h], ...]], ...] — só os retângulos, só no intervalo
            for ra, rb, rets in globals().get("BORRAR", []):
                t0, t1 = (max(ra, s["a"]) - s["a"]) * k, (min(rb, s["b"]) - s["a"]) * k
                if t1 <= t0:
                    continue
                for x, y, w, h in rets:
                    vf += (f",split[o{x}{y}][c{x}{y}];[c{x}{y}]crop={w}:{h}:{x}:{y},boxblur=lr=16:lp=4:cr=8:cp=4[b{x}{y}];"
                           f"[o{x}{y}][b{x}{y}]overlay={x}:{y}:enable='between(t,{t0:.3f},{t1:.3f})',format=yuv420p")
            ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{s['a']:.3f}", "-t", f"{s['b'] - s['a'] + 0.5:.3f}",
                    "-i", REC, "-an", "-vf", vf, "-frames:v", str(s["n"]),
                    "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "18", "-g", str(FPS), dest])
        lista.append(dest)
    (TMP / "trechos.txt").write_text("".join(f"file '{p.as_posix()}'\n" for p in lista), encoding="utf-8")
    bruto = TMP / "longo_bruto_ffmpeg.mp4"
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", TMP / "trechos.txt",
            "-c", "copy", bruto])
    print(f"ffmpeg: {len(lista)} trechos juntados")
    return bruto


def acabar(bruto, mix, capitulos):
    pf_ = TMP / "fontes"
    pf_.mkdir(exist_ok=True)
    for src in (RAIZ / "assets" / "fonts" / "Anton-Regular.ttf", Path("C:/Windows/Fonts/seguibl.ttf"),
                Path("C:/Windows/Fonts/bahnschrift.ttf")):
        (pf_ / src.name).write_bytes(src.read_bytes())
    ass = (TMP / "legendas.ass").as_posix().replace(":", "\\:")
    fd = pf_.as_posix().replace(":", "\\:")
    r_ = ps.run(["ffmpeg", "-hide_banner", "-i", mix, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    js = json.loads(r_.stderr[r_.stderr.rfind("{"):r_.stderr.rfind("}") + 1])
    OUT.mkdir(parents=True, exist_ok=True)
    final = OUT / f"{NOME}.mp4"
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", bruto, "-i", mix, "-map", "0:v", "-map", "1:a",
            "-vf", f"subtitles='{ass}':fontsdir='{fd}'", *ps.ENC,
            "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
                   f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true",
            "-ar", str(SR), "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", final])
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", final, "-vf", "scale=640:360", "-c:v", "libx264", "-crf", "32",
            "-preset", "medium", "-c:a", "aac", "-b:a", "96k", OUT / f"celular_{NOME}.mp4"])
    (OUT / "capitulos.txt").write_text("\n".join(f"{int(t // 60)}:{int(t % 60):02d} {c}" for t, c in capitulos) + "\n", encoding="utf-8")
    return final


def _main():
    sys.stdout.reconfigure(encoding="utf-8")
    TMP.mkdir(parents=True, exist_ok=True)
    tr, total = roteiro()
    # 21/11: roteiro salvo para os overlays de build (overlays_build.py longo ...)
    (TMP / "roteiro.json").write_text(json.dumps({"trechos": tr, "total": total, "pular": 1}, ensure_ascii=False),
                                      encoding="utf-8")
    a0 = min(s["a"] for s in tr) - 1
    b0 = max(s["b"] for s in tr) + 1
    print(f"roteiro: {len(tr)} trechos · {total / 60:.1f} min · fonte {a0:.0f}–{b0:.0f} s")
    # transcrição revisada (microfone = Bruno; mix sem o Bruno = Rita/Gomes pelo log) da partida inteira
    rp.REC, rp.PROJ = REC, PROJ
    sd.CORRIGE_FALAS[NOME] = CORRIGE
    ld.PROJ = sd.transcricao_trechos(NOME, PROJ, [(a0 + 2, b0 - 2)])
    ld.GANCHO = GANCHO
    ld.EXCLUIR_FALAS = ()
    tr, total = fala_a_100(tr)
    (TMP / "roteiro.json").write_text(json.dumps({"trechos": tr, "total": total, "pular": 1}, ensure_ascii=False),
                                      encoding="utf-8")
    capitulos, falas = legendas_longo(tr, total)
    mix = mixagem(tr, total)
    # 20/11 (Bruno): "não é pra tentar tirar o sofá do fundo" → sem borrado na webcam embutida: o DaVinci usa a gravação original
    bruto = montar_ffmpeg(tr)
    final = acabar(bruto, mix, capitulos)
    print(f"pronto: {final} · {total / 60:.1f} min")


def legendas_longo(tr, total):
    """Escreve TMP/legendas.ass (legenda atual ou estilo D, ver legenda_d.ligado) e devolve (capitulos, falas)."""
    tr100 = [s for s in tr[1:] if s["vel"] == 100]
    capitulos, falas = ld.montar_ass(tr100, total, TMP / "legendas.ass")
    # a abertura repete um trecho do final: legendas dela num ASS à parte e juntadas (senão a fala só apareceria uma vez)
    _, falas_ab = ld.montar_ass([tr[0]], total, TMP / "legendas_abertura.ass")
    L = (TMP / "legendas.ass").read_text(encoding="utf-8").rstrip("\n").split("\n")
    L = [ln for ln in L if "\\fs150" not in ln and not (ln.startswith("Dialogue: 4,0:00:00.00") and "1920 1080" in ln)]
    L += [ln for ln in (TMP / "legendas_abertura.ass").read_text(encoding="utf-8").split("\n")
          if ln.startswith("Dialogue:") and (",Leg," in ln or ",Chip," in ln or ",D," in ln or ("\\pos(40,40)" in ln))]
    fim_ab = tr[0]["n"] / FPS                                  # gancho DEPOIS da abertura fria (não escurece a quadra kill)
    L.append(f"Dialogue: 4,{ps.ts(fim_ab)},{ps.ts(fim_ab + 2.4)},Box,,0,0,0,,{{\\an7\\pos(0,0)\\1c&H000000&\\alpha&H60&\\bord0\\shad0\\fad(80,250)\\p1}}m 0 0 l 1920 0 1920 1080 0 1080{{\\p0}}")
    for i, ln in enumerate(GANCHO.split("\n")):
        L.append(f"Dialogue: 5,{ps.ts(fim_ab + 0.15 * i)},{ps.ts(fim_ab + 2.4)},Cap,,0,0,0,,{{\\pos(960,{440 + 190 * i})\\fs140\\frz{-2 if i == 0 else 2}"
                 f"\\fscx170\\fscy170\\t(0,120,\\fscx95\\fscy95)\\t(120,200,\\fscx100\\fscy100)\\fad(0,250){'\\c&H3DE0FF&' if i else ''}}}{ln}")
    for s in tr[1:]:                      # 22/11: replay em câmera lenta (corte editorial) ganha rótulo — sem ele parece tempo morto
        if s["vel"] < 100:
            L.append(f"Dialogue: 6,{ps.ts(s['out'] + 0.1)},{ps.ts(s['out'] + s['n'] / FPS - 0.2)},Chip,,0,0,0,,"
                     f"{{\\an7\\pos(48,64)\\fs46\\bord7\\3c&H140C1E&\\c&H3DD2FF&\\fad(150,150)}}▶ REPLAY · CÂMERA LENTA")
    if ld.legenda_d.ligado(ld.LEGENDA):    # efeitos só com evento da Riot, só em trecho a 100%
        riot = ld.legenda_d.riot_json(RAIZ, PROJ, JOGO)
        if riot and globals().get("RIOT_ATRASO_S"):   # 22/11: a Riot registra ~3 s depois do que aparece na tela
            riot = {**riot, "inicio_jogo_na_gravacao_s": riot["inicio_jogo_na_gravacao_s"] - RIOT_ATRASO_S}
        if riot:
            ocup = ld.legenda_d.ocupado_overlays(riot, tr[1:], total)
            fx, log = ld.legenda_d.efeitos_riot(riot, tr100, total, "H", ocup)
            L += fx
            (TMP / "efeitos_d.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"efeitos D (Riot): {len(log)}")
    (TMP / "legendas.ass").write_text("\n".join(L) + "\n", encoding="utf-8")
    falas += falas_ab
    print(f"legendas: {len(falas)} · capítulos: {capitulos} · estilo {'D' if ld.legenda_d.ligado(ld.LEGENDA) else 'atual'}")
    return capitulos, falas


if __name__ == "__main__":
    _main()
