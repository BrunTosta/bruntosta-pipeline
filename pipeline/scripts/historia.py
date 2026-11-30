"""Série "Histórias do Turno" (12/11): o Bruno conta histórias pela webcam e uma partida com lutas roda por baixo.

- Voz: faixa do microfone da gravação principal (OBS a:1); imagem do rosto: CAM_*.mp4 (a CAM não tem som).
- Corta só as pausas longas: palavras com buraco > PAUSA_S viram uma pausa curta (~0,4 s). Nada mais é cortado.
- Gancho: um trecho forte da própria história nos primeiros segundos, com o título por cima; depois a história inteira.
- Fundo: as lutas da partida escolhida (kills, assistências e mortes do Bruno pela Riot), em ordem, sem tela cinza,
  com o som do jogo bem baixo por baixo da voz (-26 dB).
- Rosto num quadro grande no canto de baixo à direita (tapa a webcam antiga que vem gravada na partida).
- Legenda da fala em blocos curtos, cards de capítulo, convite no fim ("rapaziada", regra 8).
- Shorts verticais: rosto em cima, jogo embaixo, legenda no meio.

Uso: .venv/Scripts/python.exe scripts/historia.py <projeto_historia>
Config: trabalho/<projeto>/historia.json (gravacao, cam, fundo_projeto, gancho [a,b], titulo_gancho, capitulos, shorts).
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import editar as E  # noqa: E402
import short_v2 as V  # noqa: E402

W, H = 1920, 1080
PAUSA_S = 0.8
CORRECOES = {}
CAM_BOX = (816, 459, 1076, 621)   # largura, altura, x, y do quadro do rosto
COR = "0x8A4DFF"


def ts(x):
    return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"


def palavras(trans):
    return [w for s in trans for w in (s.get("palavras") or [])]


def falas_continuas(ws, ini=0.0, fim=1e9):
    """Intervalos de fala dentro de [ini, fim]: junta palavras com buraco <= PAUSA_S; margem 0,15 s antes/0,25 s depois."""
    out = []
    for w in ws:
        if w["i"] < ini - 0.05 or w["f"] > fim + 0.05:
            continue
        a, b = max(ini, w["i"] - 0.15), min(fim, w["f"] + 0.25)
        if out and a <= out[-1][1] + (PAUSA_S - 0.4):
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out if b - a > 0.15]


def cortar(fonte, trechos, destino, video=True, audio_map=None, vf=None, cwd=None):
    """Junta os trechos [(a, b)] de um arquivo num só (select/aselect, um passe só)."""
    expr = "+".join(f"between(t\\,{a:.3f}\\,{b:.3f})" for a, b in trechos)
    (cwd / f"{destino.stem}_sel.txt").write_text(expr, encoding="utf-8")
    f = []
    if video:
        f.append(f"[0:v]select='{expr}',setpts=N/FRAME_RATE/TB{(',' + vf) if vf else ''}[v]")
    if audio_map is not None:
        f.append(f"[0:{audio_map}]aselect='{expr}',asetpts=N/SR/TB[a]")
    args = ["-i", str(fonte), "-filter_complex", ";".join(f)]
    if video:
        args += ["-map", "[v]"] + E.NVENC
    if audio_map is not None:
        args += ["-map", "[a]", "-c:a", "pcm_s16le" if destino.suffix == ".wav" else "aac", "-ar", "48000"]
    if not video:
        args += ["-vn"]
    E.ffmpeg(args + [str(destino)], cwd=cwd)


def plano_fundo(riot, off, mortes_tela, total, fim_rec):
    eu = riot["campeao"]
    ev = sorted([k["t"] + off for k in riot["kills"] if k.get("assassino") == eu] +
                [k["t"] + off for k in riot["assists"]] + [k["t"] + off for k in riot["mortes"]])
    cortes = [(m["inicio_s"] + 1.5, m["fim_s"]) for m in mortes_tela if m["fim_s"] - m["inicio_s"] > 2]
    for antes in (14, 18, 22, 26, 32, 40, 50):
        jan = []
        for t in ev:
            a, b = t - antes, t + 5
            if jan and a <= jan[-1][1] + 3:
                jan[-1][1] = b
            else:
                jan.append([a, b])
        segs = V.tirar([(max(off + 30, a), min(fim_rec, b)) for a, b in jan], cortes, minimo=2.0)
        if sum(b - a for a, b in segs) >= total + 2:
            break
    # corta no comprimento exato
    out, soma = [], 0.0
    for a, b in segs:
        if soma + (b - a) >= total + 0.5:
            out.append((a, a + total + 0.5 - soma))
            break
        out.append((a, b))
        soma += b - a
    if sum(b - a for a, b in out) < total:  # partida curta: repete do começo
        out += out[:]
    return out


def ass_cabecalho(largura, altura, estilos):
    return ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {largura}", f"PlayResY: {altura}", "WrapStyle: 2", "",
            "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
            "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
            "MarginR, MarginV, Encoding"] + estilos + ["", "[Events]",
                                                       "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]


def legendas(ws, mapa, estilo, max_p=4):
    linhas, bloco = [], []
    for k, w in enumerate(ws):
        bloco.append(w)
        fim = (k + 1 == len(ws) or len(bloco) >= max_p or ws[k + 1]["i"] - w["f"] > 0.5
               or w["p"].rstrip()[-1:] in ".?!,")
        if fim:
            ao, bo = mapear(bloco[0]["i"], mapa), mapear(bloco[-1]["f"], mapa)
            if ao is not None and bo is not None and bo > ao:
                txt = " ".join(x["p"].strip() for x in bloco).strip(" ,.")
                for de, para in CORRECOES.items():
                    txt = txt.replace(de, para)
                txt = E.censurar(txt).upper()
                if txt:
                    linhas.append(f"Dialogue: 1,{ts(ao)},{ts(max(bo, ao + 0.35))},{estilo},,0,0,0,,{txt}")
            bloco = []
    return linhas


def mapear(t, mapa):
    for a, b, so in mapa:
        if a - 0.02 <= t <= b + 0.02:
            return so + (t - a)
    return None


def montar_mapa(trechos, inicio=0.0):
    mapa, t = [], inicio
    for a, b in trechos:
        mapa.append((a, b, t))
        t += b - a
    return mapa, t


def longo(projeto, cfg, pasta, trans, ws):
    video = E.PASTA / cfg["gravacao"]
    cam = E.PASTA / cfg["cam"]
    ga, gb = cfg["gancho"]
    gancho = falas_continuas(ws, ga, gb)
    corpo = falas_continuas(ws)
    trechos = gancho + corpo
    mapa_g, t_g = montar_mapa(gancho)
    mapa_c, total = montar_mapa(corpo, t_g)
    print(f"  fala: {sum(b - a for a, b in corpo) / 60:.1f} min (bruto {ws[-1]['f'] / 60:.1f} min) · "
          f"gancho {t_g:.1f} s · total {total / 60:.1f} min")
    d = pasta / "longo"
    d.mkdir(exist_ok=True)
    cx, cy = (cfg.get("cam_crop") or [0, 0, 1920, 1080])[:2], None
    bw, bh, bx, by = CAM_BOX
    crop = cfg.get("cam_crop") or [0, 0, 1920, 1080]
    vf_cam = f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]},scale={bw - 8}:{bh - 8},pad={bw}:{bh}:4:4:color={COR}"
    # o gancho repete um pedaço da história: select pega cada quadro uma vez só, então gancho e corpo saem
    # em arquivos separados e são juntados (12/11: o gancho tinha sumido e a legenda atrasou 8 s)
    rosto, voz = d / "rosto.mp4", d / "voz.wav"
    if not rosto.exists() or not voz.exists():
        for nome, tr in (("g", gancho), ("c", corpo)):
            cortar(cam, tr, d / f"rosto_{nome}.mp4", video=True, vf=vf_cam, cwd=d)
            cortar(video, tr, d / f"voz_{nome}.wav", video=False, audio_map="a:1", cwd=d)
        E.ffmpeg(["-i", "rosto_g.mp4", "-i", "rosto_c.mp4", "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]",
                  "-map", "[v]"] + E.NVENC + [rosto.name], cwd=d)
        E.ffmpeg(["-i", "voz_g.wav", "-i", "voz_c.wav", "-filter_complex", "[0:a][1:a]concat=n=2:v=0:a=1[a]",
                  "-map", "[a]", "-c:a", "pcm_s16le", voz.name], cwd=d)
    # fundo
    fp = E.TRABALHO / cfg["fundo_projeto"]
    finfo = json.loads((fp / "momentos.json").read_text(encoding="utf-8"))
    friot = json.loads((fp / "riot.json").read_text(encoding="utf-8"))
    foff = V.offset_riot(fp, friot)
    fvideo = Path(finfo["gravacao"])
    fvideo = fvideo if fvideo.is_absolute() else E.PASTA / fvideo
    segs = plano_fundo(friot, foff, finfo.get("mortes", []), total, float(finfo["duracao_s"]))
    print(f"  fundo: {friot['campeao']} {friot['kda']} · {len(segs)} trechos de luta")
    fundo, jogo = d / "fundo.mp4", d / "jogo.wav"
    if not fundo.exists():
        cortar(fvideo, segs, fundo, video=True, cwd=d)
    if not jogo.exists():
        cortar(fvideo, segs, jogo, video=False, audio_map="a:2", cwd=d)
    # textos
    est = ["Style: Fala,Segoe UI Black,54,&H00FFFFFF,&H00FFFFFF,&H00101010,&H96000000,1,0,0,0,100,100,0,0,1,5,2,2,40,880,150,1",
           "Style: Titulo,Segoe UI Black,76,&H004AD8FF,&H004AD8FF,&H00200820,&HA0000000,1,0,0,0,100,100,1,0,1,6,3,8,60,60,50,1",
           "Style: Cap,Segoe UI Black,44,&H00FFFFFF,&H00FFFFFF,&H00200820,&HB4000000,1,0,0,0,100,100,1,0,3,14,0,7,40,60,40,1",
           "Style: Cta,Segoe UI Black,50,&H004AD8FF,&H004AD8FF,&H00101010,&H78000000,1,1,0,0,100,100,0,0,1,4,3,8,60,60,60,1"]
    linhas = ass_cabecalho(W, H, est)
    linhas.append(f"Dialogue: 2,{ts(0)},{ts(t_g)},Titulo,,0,0,0,,{{\\fad(200,250)}}{cfg['titulo_gancho']}")
    linhas += legendas([w for w in ws if ga - 0.05 <= w["i"] <= gb + 0.05], mapa_g, "Fala")
    linhas += legendas(ws, mapa_c, "Fala")
    caps = [("0:00", "Gancho")]
    for t_rec, rotulo in cfg.get("capitulos", []):
        to = mapear(t_rec, mapa_c)
        if to is None:
            to = next((so for a, b, so in mapa_c if a >= t_rec), None)
        if to is None:
            continue
        linhas.append(f"Dialogue: 2,{ts(to)},{ts(to + 4)},Cap,,0,0,0,,{{\\fad(250,300)}}{rotulo.upper()}")
        caps.append((f"{int(to // 60)}:{int(to % 60):02d}", rotulo))
    linhas.append(f"Dialogue: 2,{ts(total - 7)},{ts(total)},Cta,,0,0,0,,{{\\fad(300,300)}}"
                  f"{cfg.get('cta', 'Rapaziada, se inscreve e acompanha a jornada')}")
    ass = d / "textos.ass"
    ass.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    final = E.SAIDA / f"{projeto}_longo.mp4"
    f = (f"[0:v]setpts=PTS-STARTPTS,eq=brightness=-0.03[bg];[1:v]setpts=PTS-STARTPTS[cam];"
         f"[bg][cam]overlay={bx}:{by}:shortest=1,subtitles={ass.name},"
         f"fade=t=in:st=0:d=0.3,fade=t=out:st={total - 0.8:.2f}:d=0.8[v];"
         f"[2:a]loudnorm=I=-16:TP=-1.5:LRA=11[vz];[3:a]volume=-26dB[jg];"
         f"[vz][jg]amix=inputs=2:duration=first:normalize=0,afade=t=out:st={total - 0.8:.2f}:d=0.8,alimiter=limit=0.95[a]")
    E.ffmpeg(["-i", fundo.name, "-i", rosto.name, "-i", voz.name, "-i", jogo.name, "-filter_complex", f,
              "-map", "[v]", "-map", "[a]"] + E.NVENC + E.AUDIO + ["-t", f"{total:.3f}", "-movflags", "+faststart",
                                                                   str(final)], cwd=d)
    return {"ficheiro": str(final.relative_to(E.PASTA)), "duracao_s": round(total, 1),
            "capitulos": [f"{a} {b}" for a, b in caps], "mapa": mapa_c, "fundo": d / "fundo.mp4"}


def short(projeto, cfg, pasta, ws, i, s):
    """Vertical 1080x1920: rosto em cima (1080x1000), jogo embaixo (1080x920), legenda no meio."""
    video, cam = E.PASTA / cfg["gravacao"], E.PASTA / cfg["cam"]
    trechos = []
    for a, b in s["trechos"]:
        trechos += falas_continuas(ws, a, b)
    mapa, total = montar_mapa(trechos)
    d = pasta / f"short{i}"
    d.mkdir(exist_ok=True)
    crop = s.get("cam_crop") or cfg.get("short_cam_crop") or [380, 0, 1160, 1074]
    rosto, voz = d / "rosto.mp4", d / "voz.wav"
    cortar(cam, trechos, rosto, video=True,
           vf=f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]},scale=1080:1000:force_original_aspect_ratio=increase,"
              f"crop=1080:1000", cwd=d)
    cortar(video, trechos, voz, video=False, audio_map="a:1", cwd=d)
    fundo = pasta / "longo" / "fundo.mp4"
    est = ["Style: Fala,Segoe UI Black,72,&H00FFFFFF,&H00FFFFFF,&H00101010,&H96000000,1,0,0,0,100,100,0,0,1,6,3,5,50,50,0,1",
           "Style: Titulo,Segoe UI Black,64,&H004AD8FF,&H004AD8FF,&H00200820,&HB4000000,1,0,0,0,100,100,1,0,3,16,0,8,40,40,70,1",
           "Style: Cta,Segoe UI Black,56,&H004AD8FF,&H004AD8FF,&H00101010,&H78000000,1,1,0,0,100,100,0,0,1,5,3,2,40,40,120,1"]
    linhas = ass_cabecalho(1080, 1920, est)
    linhas.append(f"Dialogue: 2,{ts(0)},{ts(total)},Titulo,,0,0,0,,{s['titulo']}")
    linhas += legendas(ws, mapa, "Fala", max_p=3)
    linhas.append(f"Dialogue: 2,{ts(max(0, total - 2.2))},{ts(total)},Cta,,0,0,0,,{{\\fad(200,200)}}{s['cta']}")
    ass = d / "textos.ass"
    ass.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    final = E.SAIDA / f"{projeto}_short{i}.mp4"
    inicio_fundo = s.get("fundo_s", 60.0 * i)
    f = (f"[1:v]trim=start={inicio_fundo:.2f}:duration={total:.3f},setpts=PTS-STARTPTS,"
         f"crop=840:716:420:100,scale=1080:920[jg];"
         f"[0:v]setpts=PTS-STARTPTS[rs];[rs][jg]vstack=inputs=2,"
         f"drawbox=x=0:y=998:w=1080:h=4:color={COR}:t=fill,subtitles={ass.name}[v];"
         f"[2:a]loudnorm=I=-15:TP=-1.5:LRA=11[vz];"
         f"[1:a]atrim=start={inicio_fundo:.2f}:duration={total:.3f},asetpts=PTS-STARTPTS,volume=-26dB[jg_a];"
         f"[vz][jg_a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]")
    jogo_fundo = pasta / "longo" / "fundo_com_som.mp4"
    if not jogo_fundo.exists():
        E.ffmpeg(["-i", "fundo.mp4", "-i", "jogo.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                  "-shortest", jogo_fundo.name], cwd=pasta / "longo")
    E.ffmpeg(["-i", rosto.name, "-i", str(jogo_fundo), "-i", voz.name, "-filter_complex", f, "-map", "[v]",
              "-map", "[a]"] + E.NVENC + E.AUDIO + ["-t", f"{total:.3f}", "-movflags", "+faststart", str(final)],
             cwd=d)
    # versão TikTok (< 10 MB)
    tk = E.TIKTOK / final.name
    E.TIKTOK.mkdir(exist_ok=True)
    kbps = int(9.0 * 8192 / total) - 160
    E.ffmpeg(["-i", str(final), "-c:v", "libx264", "-preset", "medium", "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k",
              "-bufsize", f"{2 * kbps}k", "-c:a", "aac", "-b:a", "128k", str(tk)], cwd=d)
    return {"ficheiro": str(final.relative_to(E.PASTA)), "duracao_s": round(total, 1),
            "tiktok": str(tk.relative_to(E.PASTA))}


def main(projeto, so=None):
    pasta = E.TRABALHO / projeto
    cfg = json.loads((pasta / "historia.json").read_text(encoding="utf-8"))
    trans = json.loads((pasta / "transcricao.json").read_text(encoding="utf-8"))["segmentos"]
    # a fala inteira entra (o corretor da gameplay descarta frases com "torre", "abate"... e cortaria a história);
    # as correções valem só para o texto da legenda
    global CORRECOES
    CORRECOES = cfg.get("correcoes_legenda", {})
    ws = palavras(trans)
    out = {}
    if not so or "longo" in so:
        out["longo"] = longo(projeto, cfg, pasta, trans, ws)
        out["longo"].pop("mapa")
        out["longo"]["fundo"] = str(out["longo"]["fundo"])
        print(f"  longo: {out['longo']['ficheiro']} · {out['longo']['duracao_s'] / 60:.1f} min")
    out["shorts"] = []
    for i, s in enumerate(cfg.get("shorts", []), 1):
        if so and f"short{i}" not in so and "shorts" not in so:
            continue
        r = short(projeto, cfg, pasta, ws, i, s)
        print(f"  short {i}: {r['ficheiro']} · {r['duracao_s']} s")
        out["shorts"].append(r)
    (pasta / "edicao_historia.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2:] or None)
