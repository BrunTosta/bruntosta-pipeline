"""Shorts dinâmicos e limpos (07/11, pedido do Bruno: "edição mais dinâmica, legendas acompanhando a fala, efeitos
suaves, efeitos sonoros — sofisticada e clean, as pessoas precisam ver a tela"). SOMA ao pipeline: não mexe no
editar.py nem no short_3tempos.py; reaproveita as funções deles e o kit (HyperFrames).

Layout (= Variante E do CLAUDE.md): rosto da webcam em cima (1080x576) · jogo recortado no Veigar (1080x1344, a câmara
segue a barra de vida verde dele) · barra do HUD (QWER, vida/mana, itens) nítida no fundo · fio fino na cor do campeão
entre câmara e jogo. Título só nos primeiros ~3 s. Nada fixo por cima do centro do jogo.

Legendas karaokê: blocos de até 3 palavras, a palavra que está a ser dita acende (dourado = Bruno, lilás = Mestre) com
um "pop" curto; quando fala o Mestre aparece a etiqueta "MESTRE". Palavras e tempos vêm do Whisper na faixa 2
(microfone, onde estão as duas vozes).

Efeitos: zoom leve (6 %) no jogo em cada kill; SFX sintetizados (sfx_din.py): whoosh nos cortes, impacto nos kills,
brilho no card, acorde quando o Mestre entra.

Uso:
  .venv\\Scripts\\python.exe scripts\\short_dinamico.py <projeto> transcrever      (faixa 2 → transcricao_mic.json)
  .venv\\Scripts\\python.exe scripts\\short_dinamico.py <projeto> [n ...]           (renderiza os "shorts_din")

projeto.json → "shorts_din": [{
   "gancho": [a, b], "segmentos": [[a, b], ...]     segundos da gravação (o gancho abre o Short)
   "topo": "TEXTO\\nDO TOPO"                          título dos primeiros ~3 s
   "kills": [t, ...]                                 segundos da gravação (zoom + impacto); confirmar na Riot/HUD
   "mestre": [[a, b], ...]                           trechos da gravação em que fala o Mestre
   "card": {"riot_t": s, "n": 2, "t": t}             card de multikill do kit (dados da Riot) no segundo t
   "rosto": [x, y, w, h]                             recorte da CAM (opcional; por defeito centrado)
   "variante": "G", "nota": "..." }]
"""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import editar as E  # noqa: E402
import kit_hf  # noqa: E402
import sfx_din  # noqa: E402

W, H = 1080, 1920
CAM_H = 576                      # rosto em cima
JOGO_H = H - CAM_H               # 1344
FONTE_ALTURA = 860               # parte do jogo usada (acima da webcam do OBS, que começa em y≈862)
HUD = (556, 950, 704, 130)       # barra de habilidades/itens na gravação 1920x1080 (medido a 07/11)
HUD_W = 1080
HUD_H = int(round(HUD[3] * HUD_W / HUD[2] / 2)) * 2
ZOOM, ZOOM_DUR = 0.06, 0.35
COR_BRUNO = "&H004AD8FF"         # dourado (BGR)
COR_MESTRE = "&H00FF8CB9"        # lilás
LEG_Y = H - HUD_H - 60           # base das legendas (logo acima do HUD)


# ------------------------------------------------------------------ câmara que segue o Veigar

def _barra_verde(frame, perto=None):
    """x da barra de vida verde (a do próprio jogador) ou None."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    m = ((hsv[:, :, 0] > 45) & (hsv[:, :, 0] < 70) & (hsv[:, :, 1] > 110) & (hsv[:, :, 2] > 120)).astype(np.uint8)
    m[FONTE_ALTURA:, :] = 0
    m[:60, :] = 0
    m[:, 1640:] = 0  # placar das vidas dos aliados à direita
    # a parte verde da barra: ~9 px de altura, 20–110 de largura, quase cheia (o raio verde de uma skill não é assim)
    n, _, st, _ = cv2.connectedComponentsWithStats(m)
    cand = [(s[0], s[2]) for s in st[1:] if 7 <= s[3] <= 12 and 18 <= s[2] <= 115 and s[4] > 0.75 * s[2] * s[3]]
    if not cand:
        return None
    if perto is not None:
        x0, _ = min(cand, key=lambda c: abs(c[0] + 45 - perto))
    else:
        x0, _ = max(cand, key=lambda c: c[1])
    return float(x0) + 45  # o verde começa à esquerda; o campeão fica ~45 px à direita


def seguir(video, a, b, passo=0.25):
    """Pontos (t relativo a 'a', x do centro) ao longo de [a, b]; sem barra → mantém o último (ou o centro)."""
    cap = cv2.VideoCapture(str(video))
    pts, ult = [], None
    t = a
    while t <= b + 1e-6:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        x = _barra_verde(fr, ult) if ok else None
        if x is not None:
            ult = x
        pts.append((t - a, x))
        t += passo
    cap.release()
    xs = [x for _, x in pts if x is not None]
    base = float(np.median(xs)) if xs else 960.0
    cheio, ult = [], None
    for tt, x in pts:
        ult = x if x is not None else (ult if ult is not None else base)
        cheio.append([tt, ult])
    # suavizar (média móvel de ~2 s) para a câmara não tremer
    v = np.array([x for _, x in cheio])
    k = 3  # ±0,75 s: segue o flash sem tremer
    if len(v) > 4:  # mediana primeiro (tira leituras soltas erradas), depois média
        from scipy.ndimage import median_filter
        v = median_filter(v, size=5, mode="nearest")
    if len(v) > 2:
        v = np.convolve(np.pad(v, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
    return [(tt, float(x)) for (tt, _), x in zip(cheio, v)]


def expr_x(pts, cw):
    """Expressão do ffmpeg (crop x em função de t) a interpolar os pontos."""
    def lim(x):
        return max(0.0, min(1920 - cw, x - cw / 2))
    pts = [(t, lim(x)) for t, x in pts]
    if len(pts) == 1:
        return f"{pts[0][1]:.1f}"
    e = f"{pts[-1][1]:.1f}"
    for (t0, x0), (t1, x1) in reversed(list(zip(pts, pts[1:]))):
        e = f"if(lt(t\\,{t1:.2f})\\,{x0:.1f}+({x1 - x0:.1f})*(t-{t0:.2f})/{t1 - t0:.2f}\\,{e})"
    return e


# ------------------------------------------------------------------ transcrição da faixa 2

def transcrever_mic(projeto, tamanho="medium"):
    import librosa
    from whisper_gpu import carregar_modelo
    pasta = E.TRABALHO / projeto
    info = json.loads((pasta / "momentos.json").read_text(encoding="utf-8"))
    video = Path(info["gravacao"])
    video = video if video.is_absolute() else E.PASTA / video
    wav = pasta / "mic.wav"
    if not wav.exists():
        E.ffmpeg(["-i", str(video), "-map", "0:a:1", "-ac", "1", "-ar", "16000", str(wav)], cwd=pasta)
    y, sr = librosa.load(str(wav), sr=16000)
    modelo = carregar_modelo(tamanho)
    segs, _ = modelo.transcribe(y, language="pt", vad_filter=True, word_timestamps=True,
                                condition_on_previous_text=False)
    out = []
    for s in segs:
        if s.end - s.start > 30:  # alucinação do Whisper (segmento gigante)
            continue
        out.append({"inicio": round(s.start, 2), "fim": round(s.end, 2), "texto": s.text.strip(), "do_jogo": False,
                    "eventos": [],
                    "palavras": [{"i": round(w.start, 2), "f": round(w.end, 2), "p": w.word.strip()} for w in s.words or []]})
        print(f"  {E.mmss(s.start)}  {s.text.strip()}")
    (pasta / "transcricao_mic.json").write_text(json.dumps({"segmentos": out}, ensure_ascii=False, indent=1),
                                                encoding="utf-8")
    return out


# ------------------------------------------------------------------ legendas karaokê

def _ts(x):
    return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"


def ass_karaoke(transcricao, trechos, mestre, destino, correcoes=None):
    """trechos: [(ini, fim, saida_ini)] da gravação. mestre: [[a, b]] da gravação. correcoes: {"errado": "certo"}."""
    correcoes = correcoes or {}

    def do_mestre(t):
        return any(a - 0.05 <= t <= b + 0.05 for a, b in mestre)

    eventos = []
    for ini, fim, so in trechos:
        for s in transcricao:
            if s["fim"] <= ini or s["inicio"] >= fim:
                continue
            ws = [w for w in s["palavras"] if ini <= w["i"] < fim and w["p"].strip()]
            grupos = []
            for w in ws:
                ult = grupos[-1][-1] if grupos else None
                quebra = (not grupos or len(grupos[-1]) >= 3 or w["i"] - min(ult["f"], ult["i"] + 0.9) > 0.5
                          or ult["p"].rstrip()[-1:] in ".?!")
                if quebra:
                    grupos.append([w])
                else:
                    grupos[-1].append(w)
            for g in grupos:
                pal = [correcoes.get(w["p"].strip(" ,.!?").lower(), w["p"]) for w in g]
                pal = [E.censurar(p).upper().strip(",.") for p in pal]
                fala_m = do_mestre((g[0]["i"] + g[-1]["f"]) / 2)
                cor = COR_MESTRE if fala_m else COR_BRUNO
                fim_g = so + min(g[-1]["f"], g[-1]["i"] + 0.9, fim) - ini
                for k, w in enumerate(g):
                    a = so + w["i"] - ini
                    b = so + g[k + 1]["i"] - ini if k + 1 < len(g) else fim_g
                    if b <= a:
                        continue
                    partes = []
                    for j, p in enumerate(pal):
                        if j == k:
                            partes.append(f"{{\\c{cor}\\fscx112\\fscy112}}{p}{{\\c&H00FFFFFF&\\fscx100\\fscy100}}")
                        else:
                            partes.append(p)
                    pop = "{\\fscx88\\fscy88\\t(0,90,\\fscx100\\fscy100)}" if k == 0 else ""
                    eventos.append((a, b, pop + " ".join(partes), fala_m))
    if not eventos:
        return False
    eventos.sort()
    eventos = [(a, min(b, eventos[i + 1][0]) if i + 1 < len(eventos) else b, t, m)
               for i, (a, b, t, m) in enumerate(eventos)]
    marg = H - LEG_Y
    linhas = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, "
        "MarginV, Encoding",
        f"Style: Fala,Segoe UI Black,66,&H00FFFFFF,&H00FFFFFF,&H0018030B,&H9018030B,1,0,0,0,100,100,1,0,1,4,2,2,50,50,{marg},1",
        f"Style: Tag,Segoe UI Black,30,&H00FFFFFF,&H00FFFFFF,&H00FF8CB9,&H00000000,1,0,0,0,100,100,6,0,3,10,0,2,50,50,"
        f"{marg + 96},1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    linhas += [f"Dialogue: 1,{_ts(a)},{_ts(b)},Fala,,0,0,0,,{t}" for a, b, t, _ in eventos]
    # etiqueta MESTRE: um bloco contínuo enquanto ele fala (junta eventos com < 0,6 s de intervalo)
    tags = []
    for a, b, _, m in eventos:
        if not m:
            continue
        if tags and a - tags[-1][1] < 0.6:
            tags[-1][1] = b
        else:
            tags.append([a, b])
    linhas += [f"Dialogue: 0,{_ts(a)},{_ts(b)},Tag,,0,0,0,,{{\\fad(120,120)}}MESTRE" for a, b in tags]
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return [(a, b) for a, b in tags]


# ------------------------------------------------------------------ render

def mapear(t, mapa):
    for a, b, so in mapa:
        if a - 0.01 <= t <= b + 0.01:
            return so + (t - a)
    return None


def render(projeto, i, s, proj, info, transcricao, video, cam, pasta, riot):
    campeao = proj["campeao"]
    nome = f"{projeto}_din{i}"
    # trecho [a, b] ou [a, b, v]: com v, o som vem de [a, b] e a imagem de [v, v + (b - a)] (corte em J/L — 08/11:
    # tapar a loja aberta enquanto o Bruno/Mestre falam, sem perder a fala)
    brutos = [list(s["gancho"])] + [list(x) for x in s["segmentos"]]
    todos = [(x[0], x[1]) for x in brutos]
    v_ini = [x[2] if len(x) > 2 else x[0] for x in brutos]
    mapa, t_out = [], 0.0
    for a, b in todos:
        mapa.append((a, b, t_out))
        t_out += b - a
    total = t_out

    # câmara a seguir o Veigar em cada trecho
    cw = int(round(FONTE_ALTURA * W / JOGO_H / 2)) * 2
    xs = [expr_x(seguir(video, v, v + (b - a)), cw) for (a, b), v in zip(todos, v_ini)]

    # kit: título dos 3 primeiros s + card de multikill
    kit = pasta / "kit"
    jobs = []
    p_tit, _ = kit_hf.titulo(kit, f"din{i}", s["topo"], campeao, W, H, y=CAM_H - 150, segura=False, dur=3.0,
                             kicker=f"{campeao} {proj['funcao']}", fonte_max=84)
    jobs.append(p_tit)
    card = None
    if s.get("card"):
        r2 = json.loads(json.dumps(riot).replace("FiddleSticks", "Fiddlesticks"))
        cp = kit_hf.multikill(kit, r2, s["card"]["riot_t"], s["card"]["n"], f"{campeao} {proj['funcao']}")
        t0 = mapear(s["card"]["t"], mapa)
        if t0 is None:
            raise SystemExit("card fora dos trechos")
        card = (cp, t0)
        jobs.append(cp)
    webms = kit_hf.renderizar(jobs)

    # legendas
    ass_nome = f"din{i}.ass"
    tags = ass_karaoke(transcricao, mapa, s.get("mestre", []), pasta / ass_nome, proj.get("correcoes_legenda"))

    # SFX
    ev = [("whoosh", so - 0.12) for _, _, so in mapa[1:]]
    kills_out = [x for x in (mapear(t, mapa) for t in s.get("kills", [])) if x is not None]
    ev += [("impacto", t) for t in kills_out]
    if card:
        ev.append(("brilho", card[1] + 0.15))
    ev.append(("brilho", 0.05))  # título a entrar
    if tags:
        ev.append(("mestre", max(0.0, tags[0][0] - 0.1)))
    sfx = sfx_din.trilha(ev, total, pasta / f"din{i}_sfx.wav")

    # entradas
    inp, offs = [], []
    for a, b in todos:
        e, o = E.entrada(video, a)
        inp += e
        offs.append(o)
    n = len(todos)
    k_vid, v_offs = [], []
    for j, (a, b) in enumerate(todos):
        if v_ini[j] == a:
            k_vid.append(j)
            v_offs.append(offs[j])
        else:
            e, o = E.entrada(video, v_ini[j])
            k_vid.append(sum(1 for x in inp if x == "-i"))
            inp += e
            v_offs.append(o)
    k_cam = []
    if cam:
        cam_offs = []
        for a, b in todos:
            e, o = E.entrada(cam, a)
            k_cam.append(sum(1 for x in inp if x == "-i"))
            inp += e
            cam_offs.append(o)

    def idx():
        return sum(1 for x in inp if x == "-i")

    rx, ry, rw, rh = s.get("rosto") or [240, 220, 1440, 768]
    zoom = "+".join(f"{ZOOM}*exp(-pow((t-{t:.3f})/{ZOOM_DUR / 2:.3f}\\,2))" for t in kills_out) or "0"
    f = ""
    for j, (a, b) in enumerate(todos):
        d = b - a
        f += (f"[{k_vid[j]}:v]trim=start={v_offs[j]:.3f}:duration={d:.3f},setpts=PTS-STARTPTS,split[s{j}][h{j}];"
              f"[s{j}]crop={cw}:{FONTE_ALTURA}:'{xs[j]}':0,scale={W}:{JOGO_H}:flags=lanczos[g{j}];"
              f"[h{j}]crop={HUD[2]}:{HUD[3]}:{HUD[0]}:{HUD[1]},scale={HUD_W}:{HUD_H}:flags=lanczos[u{j}];"
              f"[{j}:a]atrim=start={offs[j]:.3f}:duration={d:.3f},asetpts=PTS-STARTPTS,"
              f"afade=t=in:d=0.02,afade=t=out:st={d - 0.02:.3f}:d=0.02[a{j}];")
        if cam:
            f += (f"[{k_cam[j]}:v]trim=start={cam_offs[j]:.3f}:duration={d:.3f},setpts=PTS-STARTPTS,"
                  f"crop={rw}:{rh}:{rx}:{ry},scale={W}:{CAM_H}:flags=lanczos[c{j}];")
    f += "".join(f"[g{j}][a{j}]" for j in range(n)) + f"concat=n={n}:v=1:a=1[gv][ga];"
    f += "".join(f"[u{j}]" for j in range(n)) + f"concat=n={n}:v=1:a=0[hud];"
    # zoom leve nos kills (escala por frame e volta a cortar ao centro)
    f += (f"[gv]scale=w='2*trunc({W}*(1+{zoom})/2)':h='2*trunc({JOGO_H}*(1+{zoom})/2)':eval=frame,"
          f"crop={W}:{JOGO_H}:(iw-{W})/2:(ih-{JOGO_H})/2[gz];")
    cor = kit_hf.tema(campeao).get("cor", "#8A4DFF").replace("#", "0x")
    f += f"color=c=black:s={W}x{H}:r=60:d={total:.3f}[base];[base][gz]overlay=0:{CAM_H}[b1];"
    if cam:
        f += "".join(f"[c{j}]" for j in range(n)) + f"concat=n={n}:v=1:a=0[cv];[b1][cv]overlay=0:0[b2];"
    else:
        f += "[b1]null[b2];"
    # sombra suave por cima do HUD + HUD nítido + fio do tema na junção câmara/jogo
    f += (f"[b2]drawbox=x=0:y={H - HUD_H - 40}:w={W}:h=40:color=black@0.35:t=fill,"
          f"drawbox=x=0:y={CAM_H - 2}:w={W}:h=4:color={cor}@0.95:t=fill[b3];"
          f"[b3][hud]overlay=0:{H - HUD_H}[b4]")
    ult, nv = "b4", 0

    def webm(w, t0, x, y):
        nonlocal f, ult, nv
        k = idx()
        inp.extend(["-c:v", "libvpx-vp9", "-i", str(w)])
        nv += 1
        f += f";[{k}:v]setpts=PTS-STARTPTS+{t0:.3f}/TB[w{nv}];[{ult}][w{nv}]overlay={x}:{y}:eof_action=pass[o{nv}]"
        ult = f"o{nv}"

    webm(webms[0], 0.0, 0, 0)
    if card:
        webm(webms[1], card[1], (W - 840) // 2 - 70, CAM_H - 230)
    f += f";[{ult}]subtitles={ass_nome}[v]" if tags is not False else f";[{ult}]null[v]"
    k = idx()
    inp += ["-i", str(sfx)]
    f += f";[{k}:a]volume=1.0[sx];[ga][sx]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[am]"

    E.SAIDA.mkdir(exist_ok=True)
    saida = E.SAIDA / f"{nome}.mp4"
    E.ffmpeg(inp + ["-filter_complex", f, "-map", "[v]", "-map", "[am]"] + E.NVENC + E.AUDIO +
             ["-t", f"{total:.3f}", "-movflags", "+faststart", str(saida)], cwd=pasta)
    if not E.primeiro_frame_ok(saida):
        raise RuntimeError(f"{saida.name} começa com ecrã preto")
    v = {"tipo": "short", "ficheiro": str(saida.relative_to(E.PASTA)), "duracao_s": round(E.duracao(saida), 1),
         "texto_topo": s["topo"], "nota": s.get("nota", ""), "variante": s.get("variante", "G"),
         "legendas": tags is not False, "tempos": {"gancho": s["gancho"], "segmentos": s["segmentos"]}}
    v["tiktok"] = E.versao_tiktok(v, nome, pasta)
    return v


def main(projeto, so=None):
    pasta = E.TRABALHO / projeto
    info = json.loads((pasta / "momentos.json").read_text(encoding="utf-8"))
    proj = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
    # 08/11: na gravação de 07/11 23:17 a faixa 2 (gate do microfone) perdeu quase todas as falas do Mestre, que vêm
    # pela caixa de som — "transcricao_din": "transcricao.json" usa a transcrição da faixa 1 (tem palavras também)
    tr_nome = proj.get("transcricao_din", "transcricao_mic.json")
    transcricao = json.loads((pasta / tr_nome).read_text(encoding="utf-8"))["segmentos"]
    transcricao = [s for s in transcricao if s["fim"] - s["inicio"] <= 30 and s.get("palavras")]
    riot = json.loads((pasta / "riot.json").read_text(encoding="utf-8"))
    video = Path(info["gravacao"])
    video = video if video.is_absolute() else E.PASTA / video
    cam = video.parent / f"CAM_{video.stem.replace(' ', '_')}.mp4"
    cam = cam if cam.exists() else None
    out = []
    for i, s in enumerate(proj["shorts_din"], 1):
        if so and i not in so:
            continue
        print(f"  Short dinâmico {i}: {s['topo'].splitlines()[0]}...")
        v = render(projeto, i, s, proj, info, transcricao, video, cam, pasta, riot)
        print(f"    {v['duracao_s']} s · TikTok {v['tiktok']['mb']} MB")
        out.append(v)
    (pasta / "edicao_din.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    if len(sys.argv) > 2 and sys.argv[2] == "transcrever":
        transcrever_mic(sys.argv[1])
    else:
        main(sys.argv[1], so=[int(x) for x in sys.argv[2:]] or None)
