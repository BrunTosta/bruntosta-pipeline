"""Shorts em 3 tempos (experiência E, 04/11): gancho no pico (1,5 s) → contexto com texto/card → payoff + card do kit,
a acabar em corte seco logo a seguir ao lance (loop). SOMA ao editar.py (não o altera): reaproveita as funções dele.

Uso: .venv\\Scripts\\python.exe scripts\\short_3tempos.py <projeto>
Lê trabalho\\<projeto>\\projeto.json → "shorts_3t": lista de Shorts. Cada um:
  gancho [a, b]            segundos da gravação (1,5 s no pico)
  segmentos [[a, b], ...]  contexto + payoff (cortes secos entre eles)
  topo                     título fixo no topo (kit)
  legendas                 true → legendas da fala do Bruno
  legendas_gancho          true → legendas também no gancho
  contexto [{t, texto, dur}]   legenda animada do kit no segundo t da gravação (só nos segmentos)
  card {t, kicker, heroi, detalhe, vitimas[], heroi_px, detalhe_px}   card do kit no segundo t
  ap {pops [t...]}         mostra o AP lido do HUD (recorte real) + "+1" nos segundos t
Dados só de riot.json / kda.json / HUD. Saída: saida\\<projeto>_shortN.mp4 + versão TikTok + edicao.json.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import editar as E  # noqa: E402
import kit_hf  # noqa: E402

AP_CROP = (622, 994, 70, 22)   # número do AP no HUD (1920x1080), medido a 05/11 na gravação de 04/11
AP_ESC = 5
HOOK_FADE = 0.02


def mapear(t, segs, extra_antes=0.0):
    """Segundo da gravação → segundo do Short (primeiro segmento que o contém)."""
    for ini, fim, saida_ini in segs:
        if ini - 0.01 <= t <= fim + 0.01:
            return saida_ini + (t - ini)
    return None


def png_texto(destino, linhas, x, y, tamanho, cor=(255, 255, 255), largura=1080, altura=1920, alinhar="left"):
    im = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fonte = ImageFont.truetype(E.FONTE, tamanho)
    for k, l in enumerate(linhas):
        w = d.textlength(l, font=fonte)
        xx = x if alinhar == "left" else x - w / 2
        d.text((xx, y + k * int(tamanho * 1.1)), l, font=fonte, fill=cor, stroke_width=max(4, tamanho // 9),
               stroke_fill=(0, 0, 0))
    im.save(destino)


def cartao(pasta_kit, nome, riot, c, campeao):
    _, icone_campeao, _ = kit_hf._ddragon()
    vit = c.get("vitimas", [])
    ficheiros = [(icone_campeao(campeao), f"{campeao}.png")] + [(icone_campeao(v), f"{v}.png") for v in set(vit)]
    campos = {"campeao": campeao, "kicker": c["kicker"].upper(), "heroi": c["heroi"], "detalhe": c["detalhe"],
              "heroi_px": str(c.get("heroi_px", 92)), "detalhe_px": str(c.get("detalhe_px", 30)),
              "vitimas": "".join(f'<div class="vitima"><img src="{v}.png" /><div class="x"></div></div>' for v in vit)}
    return kit_hf._montar(pasta_kit / f"cartao_{nome}", "cartao3t.html", campos, kit_hf.tema(campeao), ficheiros)


def ass_multi(transcricao, trechos, destino, margem):
    """Junta as legendas de cada trecho [(ini, fim, saida_ini)] num só .ass."""
    cab, linhas = None, []
    for k, (ini, fim, so) in enumerate(trechos):
        tmp = destino.with_name(f"{destino.stem}_{k}.ass")
        if E.escrever_ass(transcricao, ini, fim, so, tmp, 1080, 1920, margem):
            txt = tmp.read_text(encoding="utf-8").splitlines()
            ev = [l for l in txt if l.startswith("Dialogue:")]
            cab = cab or [l for l in txt if not l.startswith("Dialogue:")]
            linhas += ev
        tmp.unlink(missing_ok=True)
    if not linhas:
        return False
    destino.write_text("\n".join(cab + linhas) + "\n", encoding="utf-8")
    return True


def render(projeto, i, s, proj, info, transcricao, video, layout, cam, pasta, riot, opc=None):
    """opc (07/11, teste do mago): {"sting": bool, "nome": str, "saida_dir": Path} — sting do mago por cima do corte
    gancho→jogada (mesmos tempos, nada é acrescentado) e/ou saída noutra pasta."""
    opc = opc or {}
    campeao = proj["campeao"]
    nome = opc.get("nome") or f"{projeto}_short{i}"
    gx, gy, gw, gh = layout["jogo"]
    if cam and layout["jogo"][1] == 0:
        gh = layout["webcam"][1] - gy
    zw = int(gw * 0.72) // 2 * 2
    zx = gx + (gw - zw) // 2
    fg_h = int(round(1080 * gh / zw / 2)) * 2

    gancho = s["gancho"]
    todos = [(gancho[0], gancho[1])] + [tuple(x) for x in s["segmentos"]]
    mapa, t_out = [], 0.0
    for a, b in todos:
        mapa.append((a, b, t_out))
        t_out += b - a
    total = t_out
    principal = mapa[1:]  # sem o gancho: legendas/cards só no contexto e no payoff

    kit = pasta / "kit"
    jobs, tit = [], {}
    pasta_t, fim_texto = kit_hf.titulo(kit, f"s3t{i}", s["topo"], campeao, 1080, 1920, y=110,
                                       kicker=f"{campeao} {proj['funcao']}", segura=True)
    fg_y = max(470, fim_texto + 30)
    jobs.append(pasta_t)
    caps = []
    for k, c in enumerate(s.get("contexto", [])):
        p, _ = kit_hf.titulo(kit, f"s3t{i}_c{k}", c["texto"], campeao, 1080, 1920, y=fg_y + 40, segura=False,
                             dur=c.get("dur", 2.2))
        t0 = mapear(c["t"], principal)
        if t0 is None:
            raise SystemExit(f"contexto t={c['t']} fora dos segmentos")
        caps.append((p, t0))
        jobs.append(p)
    card = None
    if s.get("card"):
        if s["card"].get("multikill"):  # card de multikill do kit (vítimas riscadas) com dados da Riot
            r2 = json.loads(json.dumps(riot).replace("FiddleSticks", "Fiddlesticks"))
            cp = kit_hf.multikill(kit, r2, s["card"]["riot_t"], s["card"]["n"], f"{campeao} {proj['funcao']}")
        else:
            cp = cartao(kit, f"s3t{i}", riot, s["card"], campeao)
        t0 = mapear(s["card"]["t"], principal)
        if t0 is None:
            raise SystemExit("card fora dos segmentos")
        card = (cp, t0)
        jobs.append(cp)
    if opc.get("sting"):
        import sting_mago
        jobs.append(sting_mago.pasta(kit, campeao))
    webms = kit_hf.renderizar(jobs)
    webm_sting = webms[-1] if opc.get("sting") else None
    if webm_sting:
        webms = webms[:-1]
    webm_topo = webms[0]
    webm_caps = [(webms[1 + k], caps[k][1]) for k in range(len(caps))]
    webm_card = (webms[-1], card[1]) if card else None

    # entradas
    inp, offs = [], []
    for a, b in todos:
        e, o = E.entrada(video, a)
        inp += e
        offs.append(o)
    n = len(todos)
    inp += ["-c:v", "libvpx-vp9", "-i", str(webm_topo)]
    k_topo = n
    k_cam = []
    cam_offs = []
    if cam:
        for a, b in todos:
            e, o = E.entrada(cam, a)
            k_cam.append(sum(1 for x in inp if x == "-i"))
            inp += e
            cam_offs.append(o)
    extra_idx = lambda: sum(1 for x in inp if x == "-i")  # noqa: E731

    f = ""
    for j, (a, b) in enumerate(todos):
        d = b - a
        f += (f"[{j}:v]trim=start={offs[j]:.3f}:duration={d:.3f},setpts=PTS-STARTPTS[v{j}];"
              f"[{j}:a]atrim=start={offs[j]:.3f}:duration={d:.3f},asetpts=PTS-STARTPTS,"
              f"afade=t=in:d={HOOK_FADE},afade=t=out:st={d - HOOK_FADE:.3f}:d={HOOK_FADE}[a{j}];")
    f += "".join(f"[v{j}][a{j}]" for j in range(n)) + f"concat=n={n}:v=1:a=1[cv][ca];"
    if cam:
        for j, (a, b) in enumerate(todos):
            f += f"[{k_cam[j]}:v]trim=start={cam_offs[j]:.3f}:duration={b - a:.3f},setpts=PTS-STARTPTS[cm{j}];"
        f += "".join(f"[cm{j}]" for j in range(n)) + f"concat=n={n}:v=1:a=0[cc];"
    ap = s.get("ap")
    f += (f"[cv]split={3 if ap else 2}[c1][c2]{'[c4]' if ap else ''};"
          f"[c1]crop={gw}:{gh}:{gx}:{gy},scale=-2:1920,crop=1080:1920,boxblur=25:2,eq=brightness=-0.12[bg];"
          f"[c2]crop={zw}:{gh}:{zx}:{gy},scale=1080:{fg_h}:flags=lanczos[fg];[bg][fg]overlay=0:{fg_y}[b1];")
    ultimo = "b1"
    if cam:
        f += (f"[cc]scale=1080:-2,pad=iw:ih+6:0:3:{E.MOLDURA}[cam];[b1][cam]overlay=0:{fg_y + fg_h + 20}[b2];")
        ultimo = "b2"
    f += f"[{k_topo}:v]tpad=stop_mode=clone:stop_duration=120[tp];[{ultimo}][tp]overlay=0:0:shortest=1[o0]"
    ultimo, nov = "o0", 0

    def sobrepor_webm(webm, t0, x, y):
        nonlocal f, ultimo, nov, inp
        k = extra_idx()
        inp += ["-c:v", "libvpx-vp9", "-i", str(webm)]
        nov += 1
        f += (f";[{k}:v]setpts=PTS-STARTPTS+{t0:.3f}/TB[w{nov}];[{ultimo}][w{nov}]overlay={x}:{y}:eof_action=pass[o{nov}]")
        ultimo = f"o{nov}"

    for w, t0 in webm_caps:
        sobrepor_webm(w, t0, 0, 0)
    if webm_card:
        sobrepor_webm(webm_card[0], webm_card[1], (1080 - 840) // 2 - 70, fg_y + 30 - 200)
    if ap:
        x0, y0, w0, h0 = AP_CROP
        ix, iy = 40, fg_y + 405
        f += (f";[c4]crop={w0}:{h0}:{x0}:{y0},scale={w0 * AP_ESC}:{h0 * AP_ESC}:flags=lanczos,"
              f"pad=iw+8:ih+8:4:4:{E.MOLDURA}[apv];[{ultimo}][apv]overlay={ix}:{iy}[oap]")
        ultimo = "oap"
        lab = pasta / f"s3t{i}_ap_label.png"
        png_texto(lab, ["PODER DE HABILIDADE (AP)"], ix, iy - 46, 34)
        pngs = [(lab, 0.0, total)]
        for k, tp in enumerate(ap.get("pops", [])):
            popp = pasta / f"s3t{i}_pop{k}.png"
            png_texto(popp, ["+1"], ix + w0 * AP_ESC + 40, iy + 4, 96, cor=(255, 215, 0))
            for a, b, so in mapa:
                if a - 0.01 <= tp <= b + 0.01:
                    pngs.append((popp, so + (tp - a), so + (tp - a) + 1.1))
        for png, a, b in pngs:
            k = extra_idx()
            inp += ["-loop", "1", "-i", str(png)]
            nov += 1
            f += (f";[{k}:v]format=rgba[p{nov}];[{ultimo}][p{nov}]overlay=0:0:shortest=1:"
                  f"enable='between(t,{a:.3f},{b:.3f})'[o{nov}]")
            ultimo = f"o{nov}"

    audio_final = "[ca]"
    if webm_sting:  # sting do mago por cima do corte gancho→jogada (tela tapada aos 0,3 s do sting)
        import sting_mago
        t_st = mapa[1][2] - sting_mago.CORTE
        wav = sting_mago.som(pasta / "sting.wav")
        sobrepor_webm(webm_sting, t_st, 0, 0)
        k = extra_idx()
        inp += ["-i", str(wav)]
        ms = int(t_st * 1000)
        f += f";[{k}:a]adelay={ms}|{ms},volume=0.9[sa];[ca][sa]amix=inputs=2:duration=first:normalize=0[am]"
        audio_final = "[am]"
    margem_leg = 1920 - (fg_y + fg_h) + 40 if cam or "webcam" in layout else 400
    ass_nome = f"short3t_{i}.ass"
    trechos = (([(gancho[0], gancho[1], 0.0)] if s.get("legendas_gancho") else []) +
               [(a, b, so) for a, b, so in principal]) if s.get("legendas") else []
    tem_leg = bool(trechos) and ass_multi(transcricao, trechos, pasta / ass_nome, margem_leg)
    f += (f";[{ultimo}]subtitles={ass_nome}[v]" if tem_leg else f";[{ultimo}]null[v]")

    saida_dir = opc.get("saida_dir") or E.SAIDA
    saida_dir.mkdir(parents=True, exist_ok=True)
    saida = saida_dir / f"{nome}.mp4"
    E.ffmpeg(inp + ["-filter_complex", f, "-map", "[v]", "-map", audio_final] + E.NVENC + E.AUDIO + ["-shortest"] +
             ["-movflags", "+faststart", str(saida)], cwd=pasta)
    if not E.primeiro_frame_ok(saida):
        raise RuntimeError(f"{saida.name} começa com ecrã preto")
    falas = " ".join(E.censurar(x["texto"]) for a, b, so in principal for x in E.falas_entre(transcricao, a, b))
    v = {"tipo": "short", "ficheiro": str(saida.relative_to(E.PASTA)), "duracao_s": round(E.duracao(saida), 1),
         "momento": f"e{i}", "minuto": E.mmss(gancho[0]),
         "corte": [round(principal[0][0], 1), round(principal[-1][1], 1)], "texto_topo": s["topo"],
         "nota": s.get("nota", ""), "legendas": tem_leg, "fala_do_bruno": falas if tem_leg else "",
         "variante": s.get("variante", "E"), "tempos": {"gancho": gancho, "segmentos": s["segmentos"]}}
    if not opc:
        v["tiktok"] = E.versao_tiktok(v, nome, pasta)
        v["thumbnail_momento"] = v["momento"]
    return v


def main(projeto, so=None):
    pasta = E.TRABALHO / projeto
    info = json.loads((pasta / "momentos.json").read_text(encoding="utf-8"))
    transcricao = json.loads((pasta / "transcricao.json").read_text(encoding="utf-8"))["segmentos"]
    proj = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
    riot = json.loads((pasta / "riot.json").read_text(encoding="utf-8"))
    video = Path(info["gravacao"])
    video = video if video.is_absolute() else E.PASTA / video
    layout = E.LAYOUTS[info["formato"]]
    cam = video.parent / f"CAM_{video.stem.replace(' ', '_')}.mp4"
    cam = cam if cam.exists() else None
    E.MOLDURA = kit_hf.tema(proj.get("campeao", "")).get("cor", "#FFD700").replace("#", "0x")
    E.SAIDA.mkdir(exist_ok=True)
    f_ed = pasta / "edicao.json"
    edicao = json.loads(f_ed.read_text(encoding="utf-8")) if (so and f_ed.exists()) else {"projeto": projeto, "videos": []}
    for i, s in enumerate(proj["shorts_3t"], 1):
        if so and i not in so:
            continue
        print(f"  Short {i} (3 tempos): {s['topo'].splitlines()[0]}...")
        v = render(projeto, i, s, proj, info, transcricao, video, layout, cam, pasta, riot)
        if so and len(edicao["videos"]) >= i:
            edicao["videos"][i - 1] = v
        else:
            edicao["videos"].append(v)
        print(f"    {v['duracao_s']} s · TikTok {v['tiktok']['mb']} MB · legendas: {'sim' if v['legendas'] else 'não'}")
        (pasta / "edicao.json").write_text(json.dumps(edicao, ensure_ascii=False, indent=1), encoding="utf-8")
    return edicao


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1], so=[int(x) for x in sys.argv[2:]] or None)  # ex.: short_3tempos.py <projeto> 2  (só o Short 2)
