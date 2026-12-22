"""Mix das melhores jogadas (11/11, pedido do Bruno: "um mix das melhores jogadas, umas musiquinhas, estremecer a tela
quando der um multikill, aproveita o máximo do material"). Vídeo horizontal 1920x1080 (vídeo longo: conta horas).

- Várias partidas de uma gravação (riot_j1.json, riot_j2.json... na pasta do projeto). Cada grupo de kills (< 12 s
  entre si, regra 4) vira um clipe: frase antes / 5 s antes → kills → reação (máx. 4 s depois), TAB cortado.
- HUD sempre inteiro (regra 3), webcam pequena no canto superior esquerdo com moldura na cor do campeão.
- Multikill: punch-in de 1,25x (≤ 2 s, regra 3) + tremor de 0,3 s em cada kill + card do kit (vítimas riscadas)
  + boom.wav. Kill simples: só boom.
- Abre com o melhor multikill (gancho de ~4 s com texto), card de cada partida (resultado, KDA, dano), flash de
  0,2 s em cada corte (regra 10), música de assets/music a -27 dB com ducking na fala (regra 11), convite no fim (regra 8).

Uso: .venv/Scripts/python.exe scripts/montagem.py <projeto>
projeto.json → "montagem": {"titulo_gancho": "...", "cta": "...", "excluir": [[a, b], ...]}  (opcional)
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import editar as E  # noqa: E402
import kit_hf  # noqa: E402
import short_v2 as V  # noqa: E402
import short_dinamico as S  # noqa: E402

W, H = 1920, 1080
CAM_W, CAM_H = 480, 270
CAM_CANTO = False  # 11/11: a gravação já traz a webcam do OBS embaixo à direita; uma 2.ª webcam tapava o placar
ROSTO = [294, 150, 1332, 790]
FPS = 60
CODEC = ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "21", "-b:v", "0", "-pix_fmt", "yuv420p",
         "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]


def ts(x):
    return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"


def clipes_da_partida(n, riot, off, transcricao, video, excluir):
    """Lista de clipes: {partida, kills(rec), riot_t, multi, segs:[(a,b)]}"""
    campeao = riot["campeao"]
    rk = sorted(k["t"] for k in riot["kills"] if k.get("assassino") == campeao)
    grupos = []
    for t in rk:
        if grupos and t - grupos[-1][-1] < V.GRUPO_S:
            grupos[-1].append(t)
        else:
            grupos.append([t])
    fz = V.falas(transcricao)
    fim_jogo = riot["duracao_s"] + off
    out = []
    for g in grupos:
        kills = [t + off for t in g]
        if any(a <= kills[0] <= b for a, b in excluir):
            continue
        k0, k1 = kills[0], kills[-1]
        antes = [f for f in fz if k0 - 12 <= f[0] <= k0 - 1]
        ini = max(k0 - 6.0, antes[-1][0] - 0.2) if antes else k0 - 5.0
        depois = [f for f in fz if k1 - 0.5 <= f[0] <= k1 + 4]
        fim = min(k1 + 4.0, max(k1 + 2.0, depois[0][1] + 0.6 if depois else k1 + 2.2))
        segs = [(ini, fim)]
        # multikill: a reação falada pode vir até ~14 s depois (11/11: "Respeito, pai" veio 10 s depois do double)
        if len(g) >= 2:
            tarde = [f for f in fz if fim + 0.5 <= f[0] <= k1 + 14]
            if tarde:
                ra, rb = tarde[0][0], tarde[0][1]
                for f in tarde[1:]:
                    if f[0] - rb <= 1.2 and f[1] - ra <= 7:
                        rb = f[1]
                segs.append((ra - 0.2, rb + 0.5))
        tabs = V.tab_intervalos(video, segs, kills, fim_jogo=fim_jogo)
        if tabs:
            segs = V.tirar(segs, tabs, minimo=0.6)
        if not segs:
            continue
        out.append({"partida": n, "kills": kills, "riot_t": g[-1], "multi": len(g), "segs": segs})
    return out


def render_seg(video, cam, a, b, kills_locais, multi, destino, cor):
    """Um pedaço da gravação com webcam no canto, punch-in/tremor nos multikills."""
    d = b - a
    ev, ov = E.entrada(video, a)
    ec, oc = E.entrada(cam, a)
    zoom, tx, ty = "0", "0", "0"
    if multi >= 2 and kills_locais:
        kz = kills_locais[-1]
        zoom = f"0.25*between(t\\,{kz - 1.0:.3f}\\,{kz + 1.0:.3f})*sin(PI*(t-{kz - 1.0:.3f})/2.0)"
        tx = "+".join(f"18*sin(2*PI*27*t)*between(t\\,{k:.3f}\\,{k + 0.3:.3f})" for k in kills_locais)
        ty = "+".join(f"12*cos(2*PI*31*t)*between(t\\,{k:.3f}\\,{k + 0.3:.3f})" for k in kills_locais)
        # o tremor precisa de margem: sem punch-in no momento da kill, dá-se 3 % de zoom só durante o tremor
        zoom = zoom + "+" + "+".join(f"0.03*between(t\\,{k:.3f}\\,{k + 0.3:.3f})" for k in kills_locais)
    rx, ry, rw, rh = ROSTO
    f = (f"[0:v]trim=start={ov:.3f}:duration={d:.3f},setpts=PTS-STARTPTS,"
         f"scale=w='max({W},16*ceil({W}*(1+{zoom})/16))':h='max({H},16*ceil({H}*(1+{zoom})/16))':eval=frame,"
         f"crop={W}:{H}:'(iw-{W})/2+({tx})':'(ih-{H})/2+({ty})'[g];"
         f"[1:v]trim=start={oc:.3f}:duration={d:.3f},setpts=PTS-STARTPTS,crop={rw}:{rh}:{rx}:{ry},"
         f"scale={CAM_W - 8}:{CAM_H - 8},pad={CAM_W}:{CAM_H}:4:4:color={cor}[c];"
         + (f"[g][c]overlay=24:24[v];" if CAM_CANTO else "[c]nullsink;[g]null[v];") +
         f"[0:a:0]atrim=start={ov:.3f}:duration={d:.3f},asetpts=PTS-STARTPTS,"
         f"afade=t=in:d=0.03,afade=t=out:st={max(0.0, d - 0.03):.3f}:d=0.03[a]")
    E.ffmpeg(ev + ec + ["-filter_complex", f, "-map", "[v]", "-map", "[a]"] + CODEC +
             ["-t", f"{d:.3f}", str(destino)], cwd=destino.parent)


def trilha_montagem(total, falas_out, destino):
    """Músicas de assets/music em sequência (crossfade 2 s), -27 dB, ducking -8 dB nas falas."""
    import librosa
    import soundfile as sf
    sr = 48000
    pasta = V.ASSETS / "music"
    musicas = sorted(p for p in pasta.glob("acao_*") if p.suffix.lower() in {".mp3", ".wav", ".m4a", ".ogg"})
    if not musicas:
        musicas = sorted(p for p in pasta.glob("*") if p.suffix.lower() in {".mp3", ".wav", ".m4a", ".ogg"})
    if not musicas:
        print("  aviso: assets/music vazia — mix sem música")
        return None, []
    import random
    random.seed(int(total))
    random.shuffle(musicas)
    n = int(total * sr)
    pista = np.zeros(n, dtype=np.float32)
    pos, usadas, cf = 0, [], int(2 * sr)
    for m in musicas * 3:
        if pos >= n:
            break
        y, _ = librosa.load(str(m), sr=sr, mono=True)
        y = y[int(1.0 * sr):]  # pula o primeiro segundo (às vezes silêncio)
        seg = y[: n - pos + cf]
        if pos > 0 and len(seg) > cf:
            seg[:cf] *= np.linspace(0, 1, cf)
            pista[pos - cf:pos] *= np.linspace(1, 0, cf)
            pos -= cf
        pista[pos:pos + len(seg)] += seg[: n - pos]
        pos += len(seg)
        usadas.append(m.name)
    ganho = np.full(n, V.MUSICA_DB, dtype=np.float32)
    for fa, fb in falas_out:
        ganho[int(max(0, fa - 0.15) * sr):int(min(total, fb + 0.25) * sr)] = V.MUSICA_DB * V.DUCK_DB
    ganho = np.convolve(ganho, np.ones(2400) / 2400, mode="same")
    pista *= ganho
    pista[-int(2 * sr):] *= np.linspace(1, 0, int(2 * sr))
    sf.write(str(destino), np.stack([pista, pista], axis=1), sr)
    return destino, usadas


def main(projeto):
    pasta = E.TRABALHO / projeto
    info = json.loads((pasta / "momentos.json").read_text(encoding="utf-8"))
    pf = pasta / "projeto.json"
    proj = json.loads(pf.read_text(encoding="utf-8")) if pf.exists() else {}
    cfg = proj.get("montagem", {})
    video = Path(info["gravacao"])
    video = video if video.is_absolute() else E.PASTA / video
    cam = video.parent / f"CAM_{video.stem.replace(' ', '_')}.mp4"
    trans = json.loads((pasta / "transcricao.json").read_text(encoding="utf-8"))["segmentos"]
    trans = V.aplicar_dicionario([s for s in trans if s["fim"] - s["inicio"] <= 30 and s.get("palavras")],
                                 proj.get("correcoes_legenda"))
    V.garantir_assets(emojis=())
    saida_dir = pasta / "montagem"
    saida_dir.mkdir(exist_ok=True)

    partidas = []
    for rf in sorted(pasta.glob("riot_j*.json")):
        riot = json.loads(rf.read_text(encoding="utf-8"))
        off = V.offset_riot(pasta, riot)
        partidas.append((int(rf.stem.split("j")[-1]), riot, off))
    clipes = []
    for n, riot, off in partidas:
        c = clipes_da_partida(n, riot, off, trans, video, cfg.get("excluir", []))
        print(f"  partida {n}: {riot['campeao']} {riot['kda']} · offset {off:.1f} s · {len(c)} clipes "
              f"({sum(1 for x in c if x['multi'] >= 2)} multikill)")
        clipes += c
    cor = kit_hf.tema(partidas[0][1]["campeao"]).get("cor", "#8A4DFF").replace("#", "0x")

    # gancho: o melhor multikill (mais kills; empate → primeiro)
    melhor = max(clipes, key=lambda c: (c["multi"], -c["partida"]))
    k_last = melhor["kills"][-1]
    gancho = {"segs": [(k_last - 3.2, k_last + 1.3)], "kills": melhor["kills"], "multi": melhor["multi"],
              "partida": melhor["partida"], "riot_t": melhor["riot_t"], "gancho": True}
    ordem = [gancho] + clipes

    # render dos pedaços
    pedacos, mapa, t_out, eventos, cards, textos = [], [], 0.0, [], [], []
    total_kills = sum(len(c["kills"]) for c in clipes)
    n_kill = 0
    vistos = set()
    for ci, c in enumerate(ordem):
        if not c.get("gancho") and c["partida"] not in vistos:
            vistos.add(c["partida"])
            riot = next(r for n, r, _ in partidas if n == c["partida"])
            dano = f"{round(riot['dano_campeoes'] / 1000)}K DE DANO"
            res = "VITÓRIA" if riot["vitoria"] else "DERROTA"
            textos.append((t_out + 0.1, t_out + 2.8, "Partida",
                           f"PARTIDA {c['partida']} · {res}\\N{{\\fs44}}{riot['kda']} · {dano}"))
        for si, (a, b) in enumerate(c["segs"]):
            ks = [k - a for k in c["kills"] if a <= k <= b]
            dest = saida_dir / f"p{ci:03d}_{si}.mp4"
            if not dest.exists():
                render_seg(video, cam, a, b, ks, c["multi"], dest, cor)
            d = float(E.duracao(dest))
            pedacos.append(dest)
            mapa.append((a, b, t_out))
            for k in ks:
                eventos.append(("boom.wav", t_out + k - 0.05))
                if not c.get("gancho"):
                    n_kill += 1
                    riot_c = next(r for n, r, o in partidas if n == c["partida"])
                    off_c = next(o for n, r, o in partidas if n == c["partida"])
                    vit = min((x for x in riot_c["kills"] if x.get("assassino") == riot_c["campeao"]),
                              key=lambda x: abs(x["t"] + off_c - (a + k)))["vitima"]
                    vit = {"TwistedFate": "Twisted Fate", "JarvanIV": "Jarvan IV", "Chogath": "Cho'Gath",
                           "Belveth": "Bel'Veth", "Kaisa": "Kai'Sa"}.get(vit, vit)
                    textos.append((t_out + k + 0.05, t_out + k + 1.9, "Kill",
                                   f"{{\\fscx130\\fscy130\\t(0,180,\\fscx100\\fscy100)}}KILL {n_kill}/{total_kills}"
                                   f"\\N{{\\fs40\\c&HFFFFFF&}}{vit.upper()}"))
            if c["multi"] >= 2 and ks and not c.get("gancho"):
                cards.append((c["partida"], c["riot_t"], c["multi"], t_out + ks[-1] + 0.4))
            t_out += d
        if c.get("gancho"):
            textos.append((0.0, t_out, "Gancho", cfg.get("titulo_gancho", "3 PARTIDAS, 3 VITÓRIAS")))
    total = t_out
    cortes = [so for _, _, so in mapa[1:]]
    print(f"  {len(pedacos)} pedaços · {total / 60:.1f} min")

    lista = saida_dir / "lista.txt"
    lista.write_text("".join(f"file '{p.name}'\n" for p in pedacos), encoding="utf-8")
    junto = saida_dir / "junto.mp4"
    E.ffmpeg(["-f", "concat", "-safe", "0", "-i", lista.name, "-c", "copy", junto.name], cwd=saida_dir)

    # textos (ASS): gancho, card de partida, convite no fim
    cta = cfg.get("cta", "Se inscreve pra ver a próxima, tropa")
    textos.append((max(0.0, total - 4.0), total, "Cta", cta))
    ass = saida_dir / "textos.ass"
    linhas = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "",
              "[V4+ Styles]",
              "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
              "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
              "MarginR, MarginV, Encoding",
              "Style: Gancho,Segoe UI Black,84,&H00FFFFFF,&H00FFFFFF,&H00200820,&H96000000,1,0,0,0,100,100,2,0,1,5,4,8,60,60,60,1",
              "Style: Partida,Segoe UI Black,62,&H004AD8FF,&H004AD8FF,&H00200820,&HA0000000,1,0,0,0,100,100,1,0,3,18,0,8,60,60,330,1",
              "Style: Cta,Segoe UI Black,58,&H004AD8FF,&H004AD8FF,&H00101010,&H78000000,1,1,0,0,100,100,0,0,1,4,3,2,60,60,330,1",
              "Style: Kill,Segoe UI Black,56,&H004AD8FF,&H004AD8FF,&H00200820,&H96000000,1,0,0,0,100,100,1,0,1,4,3,7,40,60,70,1",
              "Style: Fala,Segoe UI Black,50,&H00FFFFFF,&H00FFFFFF,&H00101010,&H96000000,1,0,0,0,100,100,0,0,1,4,2,2,300,300,215,1",
              "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for a, b, est, txt in textos:
        linhas.append(f"Dialogue: 2,{ts(a)},{ts(b)},{est},,0,0,0,,{{\\fad(200,250)}}{txt}")
    # legendas da fala do Bruno (11/11): blocos de até 4 palavras, só nos clipes (não no gancho)
    mapa_clipes = mapa[1:]
    for sg in trans:
        bloco = []
        ws = sg.get("palavras") or []
        for k, w in enumerate(ws):
            bloco.append(w)
            fim = (k + 1 == len(ws) or len(bloco) >= 4 or ws[k + 1]["i"] - w["f"] > 0.5
                   or w["p"].rstrip()[-1:] in ".?!,")
            if fim:
                ao, bo = S.mapear(bloco[0]["i"], mapa_clipes), S.mapear(bloco[-1]["f"], mapa_clipes)
                if ao is not None and bo is not None and bo > ao:
                    txt = " ".join(x["p"].strip() for x in bloco).strip(" ,.").upper()
                    if txt and (len(bloco) > 1 or bo - ao >= 0.6) and not any(
                            x.upper() in txt for x in cfg.get("legendas_ignorar", [])):
                        linhas.append(f"Dialogue: 1,{ts(ao)},{ts(max(bo, ao + 0.35))},Fala,,0,0,0,,{txt}")
                bloco = []
    ass.write_text("\n".join(linhas) + "\n", encoding="utf-8")

    # cards de multikill do kit (dados da Riot da partida certa)
    kit = pasta / "kit"
    jobs = []
    for n, rt, m, _ in cards:
        riot = next(r for nn, r, _ in partidas if nn == n)
        jobs.append(kit_hf.multikill(kit, riot, rt, m, f"{riot['campeao']} {riot['funcao'] if 'funcao' in riot else 'ADC'}"))
    webms = kit_hf.renderizar(jobs) if jobs else []

    # áudio: SFX + música
    sfx = V.trilha_sfx(eventos, total, saida_dir / "sfx.wav")
    falas_out = []
    for fa, fb in V.falas(trans):
        ao, bo = S.mapear(fa, mapa), S.mapear(fb, mapa)
        if ao is not None or bo is not None:
            falas_out.append((ao if ao is not None else 0.0, bo if bo is not None else total))
    mus, usadas = trilha_montagem(total, falas_out, saida_dir / "musica.wav")

    inp = ["-i", junto.name]
    f = "[0:v]null[v0]"
    ult = "v0"
    for i, ((_, _, _, t0), w) in enumerate(zip(cards, webms)):
        inp += ["-c:v", "libvpx-vp9", "-i", str(w)]
        k = sum(1 for x in inp if x == "-i") - 1
        f += f";[{k}:v]setpts=PTS-STARTPTS+{t0:.3f}/TB[w{i}];[{ult}][w{i}]overlay=(W-w)/2-80:110:eof_action=pass[c{i}]"
        ult = f"c{i}"
    for i, c in enumerate(cortes):
        f += (f";[{ult}]drawbox=x=0:y=0:w={W}:h={H}:color=white@0.5:t=fill:"
              f"enable='between(t\\,{c - 0.06:.3f}\\,{c + 0.06:.3f})'[f{i}]")
        ult = f"f{i}"
    f += f";[{ult}]subtitles={ass.name},fade=t=in:st=0:d=0.25,fade=t=out:st={total - 0.6:.2f}:d=0.6[v]"
    k = sum(1 for x in inp if x == "-i")
    inp += ["-i", sfx.name if sfx.parent == saida_dir else str(sfx)]
    f += f";[{k}:a]volume=1.0[sx]"
    if mus:
        inp += ["-i", mus.name]
        f += f";[{k + 1}:a]volume=1.0[mu];[0:a][sx][mu]amix=inputs=3:duration=first:normalize=0"
    else:
        f += ";[0:a][sx]amix=inputs=2:duration=first:normalize=0"
    f += f",afade=t=out:st={total - 0.6:.2f}:d=0.6,alimiter=limit=0.95[a]"
    final = E.SAIDA / f"{projeto}_mix.mp4"
    E.ffmpeg(inp + ["-filter_complex", f, "-map", "[v]", "-map", "[a]"] + E.NVENC + E.AUDIO +
             ["-t", f"{total:.3f}", "-movflags", "+faststart", str(final)], cwd=saida_dir)
    # capítulos para a descrição
    caps, vistos = [], set()
    for (a, b, so), c in zip(mapa, [c for c in ordem for _ in c["segs"]]):
        if not c.get("gancho") and c["partida"] not in vistos:
            vistos.add(c["partida"])
            caps.append(f"{int(so // 60)}:{int(so % 60):02d} Partida {c['partida']}")
    resumo = {"ficheiro": str(final.relative_to(E.PASTA)), "duracao_s": round(total, 1), "clipes": len(ordem) - 1,
              "multikills": sum(1 for c in clipes if c["multi"] >= 2), "musicas": usadas,
              "capitulos": ["0:00 Gancho"] + caps}
    (pasta / "montagem.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  pronto: {final.name} · {total / 60:.1f} min · músicas {usadas}")
    return resumo


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
