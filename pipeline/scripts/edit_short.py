"""Short no formato "edit" (12/11, referência do Bruno: "Mono Fiora edit", CLAUDE.md seção 14).

Montagem só de picos: uma kill atrás da outra, cada corte com 4 batidas (8–12 nos multikills), a kill caindo
numa batida; webcam aberta em cima (~30 %), jogo embaixo com zoom no campeão e a barra de skills no rodapé;
sem legenda; tremor curto em cada kill; 1 meme pequeno no multikill (regra 10). Música = protagonista (não há voz):
-6 dB, som do jogo -15 dB por baixo.

Uso: .venv/Scripts/python.exe scripts/edit_short.py <projeto> [--musica acao_Getaway_Powder__DJ_Freedem.mp3]
     [--max-s 30]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import editar as E  # noqa: E402
import short_v2 as V  # noqa: E402

TOPO_H, JOGO_H, BARRA_H = 576, 1186, 158        # 576 + 1186 + 158 = 1920 (pares)
JOGO_CROP = (627, 688, 646, 120)                 # w, h, x, y no 1920x1080 (zoom ~1,7x no centro)
BARRA_CROP = (680, 100, 560, 980)                # barra de skills


def batidas(musica):
    import librosa
    y, sr = librosa.load(str(musica), sr=22050, mono=True)
    tempo, frames = librosa.beat.beat_track(y=y, sr=sr)
    bt = librosa.frames_to_time(frames, sr=sr)
    env = librosa.onset.onset_strength(y=y, sr=sr)
    tt = librosa.times_like(env, sr=sr)
    ok = tt > 8
    drop = float(tt[ok][np.argmax(env[ok])])
    return float(np.median(np.diff(bt))), bt, drop


def escolher(pasta, p, max_s):
    """Grupos de kill das partidas (riot_jN), multikills primeiro, depois kills tardias; ordem cronológica."""
    grupos = []
    for rf in sorted(pasta.glob("riot_j*.json")):
        riot = json.loads(rf.read_text(encoding="utf-8"))
        off = V.offset_riot(pasta, riot)
        rk = sorted(k["t"] for k in riot["kills"] if k.get("assassino") == riot["campeao"])
        gs = []
        for t in rk:
            if gs and t - gs[-1][-1] < V.GRUPO_S:
                gs[-1].append(t)
            else:
                gs.append([t])
        for g in gs:
            # edit: kills a mais de 2,5 s uma da outra viram cortes separados (cada um com 4 batidas)
            if len(g) > 1 and g[-1] - g[0] > 2.5:
                for t in g:
                    grupos.append({"kills": [t + off], "minuto": t / 60, "j": rf.stem, "multi": True})
            else:
                grupos.append({"kills": [t + off for t in g], "minuto": g[0] / 60, "j": rf.stem,
                               "multi": len(g) > 1})
    for g in grupos:
        span = g["kills"][-1] - g["kills"][0]
        g["beats"] = 4 if len(g["kills"]) == 1 else int(4 * np.ceil((span / p + 3) / 4))
        g["nota"] = (10 if g.get("multi") else 0) + g["minuto"] / 10
    escolhidos, total = [], 0.0
    for g in sorted(grupos, key=lambda g: -g["nota"]):
        d = g["beats"] * p
        if total + d > max_s:
            continue
        escolhidos.append(g)
        total += d
    return sorted(escolhidos, key=lambda g: g["kills"][0]), total


def main(projeto, musica_nome="acao_Getaway_Powder__DJ_Freedem.mp3", max_s=30.0):
    pasta = E.TRABALHO / projeto
    info = json.loads((pasta / "momentos.json").read_text(encoding="utf-8"))
    video = Path(info["gravacao"])
    video = video if video.is_absolute() else E.PASTA / video
    cam = video.parent / f"CAM_{video.stem.replace(' ', '_')}.mp4"
    musica = V.ASSETS / "music" / musica_nome
    p, bt, drop = batidas(musica)
    gs, total = escolher(pasta, p, max_s)
    print(f"  {len(gs)} cortes · {total:.1f} s · batida {p:.3f} s ({60 / p:.0f} bpm)")
    d = pasta / "edit"
    d.mkdir(exist_ok=True)
    gw, gh, gx, gy = JOGO_CROP
    bw, bh, bx, by = BARRA_CROP
    pedacos, t_out, kills_out = [], 0.0, []
    for i, g in enumerate(gs):
        dur = g["beats"] * p
        k_last = g["kills"][-1]
        ini = k_last - (dur - p)          # a última kill cai na batida antes da última
        ks = [k - ini for k in g["kills"] if ini <= k <= ini + dur]
        shake = "+".join(f"14*sin(2*PI*29*t)*between(t\\,{k:.3f}\\,{k + 0.22:.3f})" for k in ks) or "0"
        ev, ov = E.entrada(video, ini)
        ec, oc = E.entrada(cam, ini)
        f = (f"[0:v]trim=start={ov:.3f}:duration={dur:.3f},setpts=PTS-STARTPTS,split[a][b];"
             f"[a]crop={gw}:{gh}:{gx}:{gy},scale=1080:{JOGO_H}:flags=lanczos,eq=saturation=1.15,"
             f"pad=1120:{JOGO_H + 40}:20:20,crop=1080:{JOGO_H}:'20+({shake})':20[jg];"
             f"[b]crop={bw}:{bh}:{bx}:{by},scale=1080:{BARRA_H}[br];"
             f"[1:v]trim=start={oc:.3f}:duration={dur:.3f},setpts=PTS-STARTPTS,"
             f"scale=1080:-2,crop=1080:{TOPO_H}:0:(ih-{TOPO_H})/2[cm];"
             f"[cm][jg][br]vstack=inputs=3[v];"
             f"[0:a:2]atrim=start={ov:.3f}:duration={dur:.3f},asetpts=PTS-STARTPTS[aj]")
        dest = d / f"c{i:02d}.mp4"
        E.ffmpeg(ev + ec + ["-filter_complex", f, "-map", "[v]", "-map", "[aj]"] + E.NVENC + E.AUDIO +
                 ["-t", f"{dur:.3f}", str(dest)], cwd=d)
        pedacos.append(dest)
        kills_out += [t_out + k for k in ks]
        if len(g["kills"]) > 1:
            g["t_out"] = t_out + ks[-1]
        if g.get("multi") and "t_out" not in g:
            g["t_out"] = t_out + ks[-1]
        t_out += dur
    total = t_out
    (d / "lista.txt").write_text("".join(f"file '{x.name}'\n" for x in pedacos), encoding="utf-8")
    E.ffmpeg(["-f", "concat", "-safe", "0", "-i", "lista.txt", "-c", "copy", "junto.mp4"], cwd=d)
    # música: a 1.ª kill do vídeo cai numa batida forte perto do drop
    import librosa
    import soundfile as sf
    sr = 48000
    y, _ = librosa.load(str(musica), sr=sr, mono=True)
    alvo = drop - kills_out[0]
    ini_m = float(bt[np.argmin(np.abs(bt - alvo))]) if alvo > 0 else 0.0
    ini_m = ini_m - (kills_out[0] % p) if ini_m - (kills_out[0] % p) > 0 else ini_m
    pista = y[int(ini_m * sr): int(ini_m * sr) + int(total * sr)]
    pista = np.pad(pista, (0, max(0, int(total * sr) - len(pista))))
    pista[-int(0.5 * sr):] *= np.linspace(1, 0, int(0.5 * sr))
    sf.write(str(d / "musica.wav"), np.stack([pista, pista], axis=1), sr)
    # meme pequeno no multikill
    mk = next((g for g in gs if "t_out" in g), None)
    meme = V.achar_meme({"busca": "huh"}) if mk else None
    inp = ["-i", "junto.mp4", "-i", "musica.wav"]
    f = "[0:v]null[v0]"
    ult = "v0"
    if meme:
        inp += ["-i", str(meme)] if meme.suffix.lower() != ".gif" else ["-ignore_loop", "0", "-i", str(meme)]
        t0 = mk["t_out"] + 0.15
        f += (f";[2:v]scale=380:-2,setpts=PTS-STARTPTS+{t0:.3f}/TB[mm];"
              f"[{ult}][mm]overlay=(W-w)/2:{TOPO_H + 420}:enable='between(t\\,{t0:.3f}\\,{t0 + 1.4:.3f})':eof_action=pass[v1]")
        ult = "v1"
    flashes = "".join(f",drawbox=x=0:y={TOPO_H}:w=1080:h={JOGO_H}:color=white@0.35:t=fill:"
                      f"enable='between(t\\,{k:.3f}\\,{k + 0.07:.3f})'" for k in kills_out)
    f += (f";[{ult}]null{flashes},fade=t=in:st=0:d=0.15,fade=t=out:st={total - 0.4:.2f}:d=0.4[v];"
          f"[0:a]volume=-15dB[jg];[1:a]volume=-6dB[mu];[jg][mu]amix=inputs=2:duration=first:normalize=0,"
          f"alimiter=limit=0.95[a]")
    final = E.SAIDA / f"{projeto}_edit.mp4"
    E.ffmpeg(inp + ["-filter_complex", f, "-map", "[v]", "-map", "[a]"] + E.NVENC + E.AUDIO +
             ["-t", f"{total:.3f}", "-movflags", "+faststart", str(final)], cwd=d)
    tk = E.TIKTOK / final.name
    kbps = int(9.0 * 8192 / total) - 160
    E.ffmpeg(["-i", str(final), "-c:v", "libx264", "-preset", "medium", "-b:v", f"{kbps}k", "-maxrate",
              f"{kbps}k", "-bufsize", f"{2 * kbps}k", "-c:a", "aac", "-b:a", "128k", str(tk)], cwd=d)
    r = {"ficheiro": str(final.relative_to(E.PASTA)), "tiktok": str(tk.relative_to(E.PASTA)),
         "duracao_s": round(total, 1), "cortes": len(gs), "kills": len(kills_out), "musica": musica.name,
         "meme": meme.name if meme else None}
    (pasta / "edit.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  pronto: {r}")
    return r


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    mus = a[a.index("--musica") + 1] if "--musica" in a else "acao_Getaway_Powder__DJ_Freedem.mp3"
    mx = float(a[a.index("--max-s") + 1]) if "--max-s" in a else 30.0
    main(a[0], mus, mx)
