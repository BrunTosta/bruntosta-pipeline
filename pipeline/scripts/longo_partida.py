"""Vídeo longo de UMA partida (12/11, pedido do Bruno: "você só raspou o limão" — o mix usou 4 de 128 min).
Regra 3 do CLAUDE.md: partida condensada em 12 a 18 min (rotas resumidas, lutas, objetivos, desfecho), HUD sempre
inteiro, punch-in de 1,25x (≤ 2 s) só em multikill.

O que entra (tempos da Riot calibrados pelo placar, short_v2.offset_riot):
- cada luta: kills, assistências e mortes do Bruno (eventos a < 12 s viram uma luta só), com o contexto antes;
- mortes: mostra como morreu e corta a tela cinza 2,5 s depois;
- dragão / barão / arauto / atakhan que caem a < 20 s de uma luta (o resto é longe do Bruno);
- frases do Bruno durante o jogo (a personalidade do canal), até completar o alvo de duração;
- o fim: os últimos segundos do jogo + a conversa depois do GG.
Trechos a menos de 4 s um do outro viram contínuos; entre os outros, flash de 0,2 s (regra 10). TAB e tela cinza
cortados. Contador de kills, cards de fase, legenda da fala, música a -27 dB com ducking (regra 11), convite depois
da maior luta e no fim (regra 8, "rapaziada").

Uso: .venv/Scripts/python.exe scripts/longo_partida.py <projeto> <n_partida> [--alvo-min 14]
Saída: saida/<projeto>_longo_j<n>.mp4 + _capa.jpg + trabalho/<projeto>/longo_j<n>.json (capítulos, duração).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import editar as E  # noqa: E402
import build_card  # noqa: E402
import kit_hf  # noqa: E402
import montagem as M  # noqa: E402
import short_v2 as V  # noqa: E402
import short_dinamico as S  # noqa: E402

W, H = 1920, 1080
OBJETIVOS = {"DRAGON", "EARTH_DRAGON", "FIRE_DRAGON", "WATER_DRAGON", "AIR_DRAGON", "HEXTECH_DRAGON",
             "CHEMTECH_DRAGON", "ELDER_DRAGON", "BARON_NASHOR", "RIFTHERALD", "ATAKHAN"}
NOME_OBJ = {"BARON_NASHOR": "BARÃO", "RIFTHERALD": "ARAUTO", "ATAKHAN": "ATAKHAN", "ELDER_DRAGON": "DRAGÃO ANCIÃO"}
NOMES = {"TwistedFate": "Twisted Fate", "JarvanIV": "Jarvan IV", "Chogath": "Cho'Gath", "Belveth": "Bel'Veth",
         "Kaisa": "Kai'Sa", "MonkeyKing": "Wukong", "KSante": "K'Sante", "Khazix": "Kha'Zix", "Velkoz": "Vel'Koz",
         "RekSai": "Rek'Sai", "KogMaw": "Kog'Maw", "MissFortune": "Miss Fortune", "XinZhao": "Xin Zhao",
         "LeeSin": "Lee Sin", "MasterYi": "Master Yi", "DrMundo": "Dr. Mundo", "AurelionSol": "Aurelion Sol",
         "TahmKench": "Tahm Kench", "Nunu": "Nunu"}


def nome(c):
    return NOMES.get(c, c)


def trecho_ok(dest, gerar, tentativas=3):
    """12/11: o ffmpeg às vezes morre no meio sem mensagem e deixa um mp4 pela metade. Confere cada trecho
    (duração legível) e refaz até 3 vezes; só então desiste, dizendo qual trecho."""
    import time
    erro = None
    for k in range(tentativas):
        if dest.exists():
            try:
                return float(E.duracao(dest))
            except ValueError:
                dest.unlink()
        try:
            gerar()
        except RuntimeError as e:
            erro = e
            if dest.exists():
                dest.unlink()
            time.sleep(2)
    try:
        return float(E.duracao(dest))
    except Exception:
        raise RuntimeError(f"trecho {dest.name} falhou {tentativas} vezes: {str(erro)[:300]}")


def juntar(janelas, folga=4.0):
    out = []
    for a, b, info in sorted(janelas, key=lambda x: x[0]):
        if out and a <= out[-1][1] + folga:
            out[-1][1] = max(out[-1][1], b)
            out[-1][2] += info
        else:
            out.append([a, b, list(info)])
    return out


def plano(riot, off, falas, mortes_tela, alvo_s, fim_rec):
    eu = riot["campeao"]
    kills = [(k["t"] + off, "kill", k) for k in riot["kills"] if k.get("assassino") == eu]
    assists = [(k["t"] + off, "assist", k) for k in riot["assists"]]
    mortes = [(k["t"] + off, "morte", k) for k in riot["mortes"]]
    lutas = kills + assists + mortes
    finais = set(riot.get("itens_finais", [])) - {2003, 2055, 3340, 3363, 3364}
    itens = [(c["t"] + off, "item", c) for c in riot.get("compras", [])
             if c.get("tipo") == "ITEM_PURCHASED" and c.get("item") in finais]
    objs = [(m["t"] + off, "obj", m) for m in riot["monstros"]
            if m["monstro"] in OBJETIVOS and any(abs(m["t"] + off - t) < 20 for t, _, _ in lutas)]
    g0, g1 = off, off + riot["duracao_s"]
    fz = [f for f in falas if g0 + 20 <= f[0] <= g1]

    def montar(antes, extra_falas):
        jan = []
        for t, tipo, e in lutas + objs + itens:
            depois = 2.5 if tipo == "morte" else (3.0 if tipo == "obj" else 5.0 if tipo == "item" else 4.0)
            pre = 2.0 if tipo == "item" else (6.0 if tipo == "obj" else antes)
            jan.append((t - pre, t + depois, [(t, tipo, e)]))
        for a, b in extra_falas:
            jan.append((a - 0.4, b + 0.6, []))
        jan.append((g0 + 2.0, g0 + 14.0, [(g0, "inicio", {})]))           # abertura: saindo da base
        jan.append((g1 - 14.0, min(fim_rec, g1 + 22.0), [(g1, "fim", {})]))  # nexus + GG
        segs = juntar(jan)
        # tela cinza de morte: fica só 2,5 s
        cortes = [(m["inicio_s"] + 2.5, m["fim_s"]) for m in mortes_tela if m["fim_s"] - m["inicio_s"] > 3]
        limpos = []
        for a, b, info in segs:
            for x, y in V.tirar([(max(g0, a), b)], cortes, minimo=1.0):
                limpos.append([x, y, [i for i in info if x - 0.5 <= i[0] <= y + 0.5]])
        return limpos

    antes = 9.0
    escolhidas = []
    segs = montar(antes, escolhidas)
    while sum(b - a for a, b, _ in segs) < alvo_s and antes < 24:
        antes += 1.5
        segs = montar(antes, escolhidas)
    # ainda curto: as frases mais longas do Bruno fora das lutas
    if sum(b - a for a, b, _ in segs) < alvo_s:
        livres = sorted((f for f in fz if not any(a <= f[0] <= b for a, b, _ in segs)),
                        key=lambda f: -(f[1] - f[0]))
        for f in livres:
            if sum(b - a for a, b, _ in segs) >= alvo_s:
                break
            escolhidas.append(f)
            segs = montar(antes, escolhidas)
    return segs, antes


def main(projeto, n, alvo_min=14.0):
    pasta = E.TRABALHO / projeto
    info = json.loads((pasta / "momentos.json").read_text(encoding="utf-8"))
    pf = pasta / "projeto.json"
    proj = json.loads(pf.read_text(encoding="utf-8")) if pf.exists() else {}
    video = Path(info["gravacao"])
    video = video if video.is_absolute() else E.PASTA / video
    riot = json.loads((pasta / f"riot_j{n}.json").read_text(encoding="utf-8"))
    cam = video.parent / f"CAM_{video.stem.replace(' ', '_')}.mp4"
    off = V.offset_riot(pasta, riot)
    trans = json.loads((pasta / "transcricao.json").read_text(encoding="utf-8"))["segmentos"]
    trans = V.aplicar_dicionario([s for s in trans if s["fim"] - s["inicio"] <= 30 and s.get("palavras")],
                                 proj.get("correcoes_legenda"))
    falas = V.falas(trans)
    V.garantir_assets(emojis=())
    alvo = min(alvo_min * 60, riot["duracao_s"] * 0.42)
    segs, antes = plano(riot, off, falas, info.get("mortes", []), alvo, float(info["duracao_s"]))
    g1 = off + riot["duracao_s"]
    # TAB aberto (> 1 s): fora, menos perto de kill e depois do fim do jogo
    kills_rec = [t for a, b, inf in segs for t, tipo, _ in inf if tipo == "kill"]
    tabs = V.tab_intervalos(video, [(a, b) for a, b, _ in segs], kills_rec, fim_jogo=g1)
    # 12/11: as magias do Veigar (jaula do E, R) escurecem o centro e enganam o detector no meio das lutas.
    # No longo só sai TAB de verdade: dentro de um trecho, > 1,5 s e a mais de 8 s de kill/assistência/morte.
    combate = [t for _, _, inf in segs for t, tipo, _ in inf if tipo in ("kill", "assist", "morte")]
    reais = []
    for ta, tb in tabs:
        for a, b, _ in segs:
            x, y = max(ta, a), min(tb, b)
            if y - x > 1.5 and not any(x - 8 <= t <= y + 8 for t in combate):
                reais.append((x, y))
    tabs = reais
    if tabs:
        novos = []
        for a, b, inf in segs:
            for x, y in V.tirar([(a, b)], tabs, minimo=0.8):
                novos.append([x, y, [i for i in inf if x - 0.5 <= i[0] <= y + 0.5]])
        segs = novos
    bruto = sum(b - a for a, b, _ in segs)
    print(f"  partida {n}: {riot['campeao']} {riot['kda']} · offset {off:.1f} s · {len(segs)} trechos · "
          f"{bruto / 60:.1f} min (contexto antes das lutas: {antes:.0f} s) · TAB cortado: {len(tabs)}")

    cor = kit_hf.tema(riot["campeao"]).get("cor", "#8A4DFF").replace("#", "0x")
    dirt = pasta / f"longo_j{n}"
    dirt.mkdir(exist_ok=True)
    eu = riot["campeao"]
    rk = sorted(k["t"] for k in riot["kills"] if k.get("assassino") == eu)
    grupos = []
    for t in rk:
        if grupos and t - grupos[-1][-1] < V.GRUPO_S:
            grupos[-1].append(t)
        else:
            grupos.append([t])
    multis = [g for g in grupos if len(g) >= 2]

    # gancho: o melhor multikill (ou a última kill) em ~4,5 s
    if multis:
        gm = max(multis, key=len)
        g_k = [t + off for t in gm]
        gancho_txt = f"{riot['kda']} · {round(riot['dano_campeoes'] / 1000)}K DE DANO"
    else:
        g_k = [rk[-1] + off] if rk else [g1 - 5]
        gancho_txt = f"{riot['kda']} · {'VITÓRIA' if riot['vitoria'] else 'DERROTA'}"
    ordem = [{"segs": [(g_k[-1] - 3.4, g_k[-1] + 1.2)], "kills": g_k, "multi": len(g_k), "gancho": True}]
    for a, b, inf in segs:
        ks = [t for t, tipo, _ in inf if tipo == "kill"]
        ordem.append({"segs": [(a, b)], "kills": ks, "multi": max([len(g) for g in grupos
                                                                    if any(abs(g_t + off - k) < 0.6 for g_t in g
                                                                           for k in ks)] or [0]),
                      "info": inf})

    pedacos, mapa, t_out, eventos, textos, cards = [], [], 0.0, [], [], []
    n_kill, total_kills = 0, len(rk)
    fases_ditas = set()
    caps = [("0:00", "Gancho")]
    maior_luta = max(range(1, len(ordem)), key=lambda i: (ordem[i]["multi"], len(ordem[i]["kills"])), default=1)
    for ci, c in enumerate(ordem):
        (a, b), = c["segs"]
        if not c.get("gancho"):
            minuto_jogo = (a - off) / 60
            fase = "FASE DE ROTAS" if minuto_jogo < 14 else ("MEIO DO JOGO" if minuto_jogo < 25 else "FIM DE JOGO")
            if fase not in fases_ditas:
                fases_ditas.add(fase)
                titulo = fase if fase != "FASE DE ROTAS" else (
                    f"PARTIDA {n} · {nome(eu).upper()} {proj.get('funcao', 'ADC')} vs {nome(riot['adversario_rota'].split()[0]).upper()}"
                    f"\\N{{\\fs44}}{fase}")
                textos.append((t_out + 0.1, t_out + 2.8, "Partida", titulo))
                caps.append((f"{int(t_out // 60)}:{int(t_out % 60):02d}", fase.capitalize()))
        dest = dirt / f"p{ci:03d}.mp4"
        ks = [k - a for k in c["kills"] if a <= k <= b]
        d = trecho_ok(dest, lambda: M.render_seg(video, cam, a, b, ks, c["multi"], dest, cor))
        pedacos.append(dest)
        mapa.append((a, b, t_out))
        for k in ks:
            eventos.append(("boom.wav", t_out + k - 0.05))
        for t, tipo, e in c.get("info", []):
            lt = t_out + (t - a)
            if tipo == "kill":
                n_kill += 1
                textos.append((lt + 0.05, lt + 1.9, "Kill",
                               f"{{\\fscx130\\fscy130\\t(0,180,\\fscx100\\fscy100)}}KILL {n_kill}/{total_kills}"
                               f"\\N{{\\fs40\\c&HFFFFFF&}}{nome(e['vitima']).upper()}"))
            elif tipo == "obj":
                rot = NOME_OBJ.get(e["monstro"], "DRAGÃO")
                textos.append((lt, lt + 2.0, "Obj", f"{rot} {'NOSSO' if e.get('nossa') else 'DELES'}"))
        if c["multi"] >= 2 and ks and not c.get("gancho"):
            g = next(g for g in grupos if any(abs(x + off - c["kills"][-1]) < 0.6 for x in g))
            cards.append((g[-1], len(g), t_out + ks[-1] + 0.4))
            caps.append((f"{int(t_out // 60)}:{int(t_out % 60):02d}", "Double kill" if len(g) == 2 else
                         {3: "Triple kill", 4: "Quadra kill", 5: "PENTAKILL"}.get(len(g), "Multikill")))
        if ci == maior_luta and ci != len(ordem) - 1:
            textos.append((t_out + d - 3.2, t_out + d, "Cta", "Pra ver se eu chego no Diamante, acompanha a saga"))
        t_out += d
        if c.get("gancho"):
            textos.append((0.0, t_out, "Gancho", gancho_txt))
    caps.append((f"{int(max(0, t_out - 30) // 60)}:{int(max(0, t_out - 30) % 60):02d}", "O desfecho"))
    total = t_out
    print(f"  {len(pedacos)} pedaços · {total / 60:.1f} min")

    lista = dirt / "lista.txt"
    lista.write_text("".join(f"file '{p.name}'\n" for p in pedacos), encoding="utf-8")
    junto = dirt / "junto.mp4"
    E.ffmpeg(["-y", "-f", "concat", "-safe", "0", "-i", lista.name, "-c", "copy", junto.name], cwd=dirt)

    res = "VITÓRIA" if riot["vitoria"] else "DERROTA"
    textos.append((max(0.0, total - 6.0), total, "Cta",
                   f"{res} · {riot['kda']}\\NRapaziada, se inscreve e acompanha a saga até o Diamante"))
    ass = dirt / "textos.ass"
    linhas = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "",
              "[V4+ Styles]",
              "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
              "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
              "MarginL, MarginR, MarginV, Encoding",
              "Style: Gancho,Segoe UI Black,84,&H00FFFFFF,&H00FFFFFF,&H00200820,&H96000000,1,0,0,0,100,100,2,0,1,5,4,8,60,60,60,1",
              "Style: Partida,Segoe UI Black,58,&H004AD8FF,&H004AD8FF,&H00200820,&HA0000000,1,0,0,0,100,100,1,0,3,18,0,8,60,60,330,1",
              "Style: Cta,Segoe UI Black,52,&H004AD8FF,&H004AD8FF,&H00101010,&H78000000,1,1,0,0,100,100,0,0,1,4,3,2,60,60,330,1",
              "Style: Kill,Segoe UI Black,56,&H004AD8FF,&H004AD8FF,&H00200820,&H96000000,1,0,0,0,100,100,1,0,1,4,3,7,40,60,70,1",
              "Style: Obj,Segoe UI Black,40,&H00FFFFFF,&H00FFFFFF,&H00200820,&H96000000,1,0,0,0,100,100,1,0,1,3,2,7,40,60,190,1",
              "Style: Fala,Segoe UI Black,50,&H00FFFFFF,&H00FFFFFF,&H00101010,&H96000000,1,0,0,0,100,100,0,0,1,4,2,2,300,300,215,1",
              "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for a, b, est, txt in textos:
        linhas.append(f"Dialogue: 2,{M.ts(a)},{M.ts(b)},{est},,0,0,0,,{{\\fad(200,250)}}{txt}")
    ignorar = [x.upper() for x in proj.get("montagem", {}).get("legendas_ignorar", [])]
    mapa_c = mapa[1:]
    for sg in trans:
        bloco, ws = [], sg.get("palavras") or []
        for k, w in enumerate(ws):
            bloco.append(w)
            fim = (k + 1 == len(ws) or len(bloco) >= 4 or ws[k + 1]["i"] - w["f"] > 0.5
                   or w["p"].rstrip()[-1:] in ".?!,")
            if fim:
                ao, bo = S.mapear(bloco[0]["i"], mapa_c), S.mapear(bloco[-1]["f"], mapa_c)
                if ao is not None and bo is not None and bo > ao:
                    txt = " ".join(x["p"].strip() for x in bloco).strip(" ,.").upper()
                    if txt and (len(bloco) > 1 or bo - ao >= 0.6) and not any(x in txt for x in ignorar):
                        linhas.append(f"Dialogue: 1,{M.ts(ao)},{M.ts(max(bo, ao + 0.35))},Fala,,0,0,0,,{txt}")
                bloco = []
    ass.write_text("\n".join(linhas) + "\n", encoding="utf-8")

    jobs = [kit_hf.multikill(pasta / "kit", riot, rt, m, f"{eu} {proj.get('funcao', 'ADC')}") for rt, m, _ in cards]
    webms = kit_hf.renderizar(jobs) if jobs else []
    # Cards de compra vêm dos eventos oficiais da Riot/Data Dragon. Só entram se a ida à base está de fato no corte.
    avisos_item = build_card.avisos_de_item(riot, dirt)
    cards_item = []
    for av in avisos_item:
        so = S.mapear(av["t_jogo"] + off, mapa)
        if so is not None:
            cards_item.append((dirt / av["png"], so, av["item"]))
    # Um meme curto por partida, sempre depois do clímax e sem cobrir a jogada. São arquivos do acervo do Bruno.
    memes_cfg = {
        1: (2500.64, E.PASTA / "assets" / "memes" / "PACK DE MEMES - João Dias Tech" / "MEMES JPG" /
            "Saitama-thinking-gif.gif"),
        2: (4212.13, E.PASTA / "assets" / "memes" / "PACK DE MEMES - João Dias Tech" / "MEMES JPG" /
            "blinking-white.gif"),
        3: (7621.92, E.PASTA / "assets" / "memes" / "PACK DE MEMES - João Dias Tech" / "MEMES JPG" /
            "cat-zone-of-zone-out-cat.gif"),
    }
    meme = None
    if n in memes_cfg:
        fonte_t, meme_arq = memes_cfg[n]
        meme_so = S.mapear(fonte_t, mapa)
        if meme_so is not None and meme_arq.exists():
            meme = (meme_arq, meme_so)
            eventos.append(("pop.wav", meme_so))
    sfx = V.trilha_sfx(eventos, total, dirt / "sfx.wav")
    falas_out = []
    for fa, fb in falas:
        ao, bo = S.mapear(fa, mapa), S.mapear(fb, mapa)
        if ao is not None or bo is not None:
            falas_out.append((ao if ao is not None else 0.0, bo if bo is not None else total))
    mus, usadas = M.trilha_montagem(total, falas_out, dirt / "musica.wav")

    cortes = [so for (a, b, so), (pa, pb, _) in zip(mapa[1:], mapa[:-1]) if a - pb > 0.5]
    inp = ["-i", junto.name]
    f = "[0:v]null[v0]"
    ult = "v0"
    for i, ((_, _, t0), w) in enumerate(zip(cards, webms)):
        inp += ["-c:v", "libvpx-vp9", "-i", str(w)]
        k = sum(1 for x in inp if x == "-i") - 1
        f += f";[{k}:v]setpts=PTS-STARTPTS+{t0:.3f}/TB[w{i}];[{ult}][w{i}]overlay=(W-w)/2-80:110:eof_action=pass[c{i}]"
        ult = f"c{i}"
    for i, (png, t0, _) in enumerate(cards_item):
        inp += ["-loop", "1", "-t", "3.4", "-i", str(png)]
        k = sum(1 for x in inp if x == "-i") - 1
        f += (f";[{k}:v]format=rgba,fade=t=in:st=0:d=0.22:alpha=1,"
              f"fade=t=out:st=2.95:d=0.35:alpha=1,setpts=PTS-STARTPTS+{t0:.3f}/TB[it{i}];"
              f"[{ult}][it{i}]overlay=0:0:eof_action=pass[ic{i}]")
        ult = f"ic{i}"
    if meme:
        meme_arq, t0 = meme
        inp += ["-ignore_loop", "0", "-t", "1.5", "-i", str(meme_arq)]
        k = sum(1 for x in inp if x == "-i") - 1
        f += (f";[{k}:v]format=rgba,scale=330:-2,fade=t=in:st=0:d=0.12:alpha=1,"
              f"fade=t=out:st=1.22:d=0.28:alpha=1,setpts=PTS-STARTPTS+{t0:.3f}/TB[mm];"
              f"[{ult}][mm]overlay=W-w-36:H-h-190:eof_action=pass[mmo]")
        ult = "mmo"
    for i, c in enumerate(cortes):
        f += (f";[{ult}]drawbox=x=0:y=0:w={W}:h={H}:color=white@0.45:t=fill:"
              f"enable='between(t\\,{c - 0.06:.3f}\\,{c + 0.06:.3f})'[f{i}]")
        ult = f"f{i}"
    f += f";[{ult}]subtitles={ass.name},fade=t=in:st=0:d=0.25,fade=t=out:st={total - 0.8:.2f}:d=0.8[v]"
    k = sum(1 for x in inp if x == "-i")
    inp += ["-i", sfx.name if sfx.parent == dirt else str(sfx)]
    f += f";[{k}:a]volume=1.0[sx]"
    if mus:
        inp += ["-i", mus.name]
        f += f";[{k + 1}:a]volume=1.0[mu];[0:a][sx][mu]amix=inputs=3:duration=first:normalize=0"
    else:
        f += ";[0:a][sx]amix=inputs=2:duration=first:normalize=0"
    f += f",afade=t=out:st={total - 0.8:.2f}:d=0.8,alimiter=limit=0.95[a]"
    final = E.SAIDA / f"{projeto}_longo_j{n}.mp4"
    E.ffmpeg(["-y"] + inp + ["-filter_complex", f, "-map", "[v]", "-map", "[a]"] + E.NVENC + E.AUDIO +
             ["-t", f"{total:.3f}", "-movflags", "+faststart", str(final)], cwd=dirt)
    resumo = {"ficheiro": str(final.relative_to(E.PASTA)), "duracao_s": round(total, 1), "trechos": len(segs),
              "kills_mostradas": n_kill, "kills_partida": total_kills, "musicas": usadas,
              "capitulos": [f"{a} {b}" for a, b in caps],
              "offset_riot": round(off, 3),
              "itens_animados": [{"t": round(t, 2), "nome": nome} for _, t, nome in cards_item],
              "meme": meme[0].name if meme else None,
              "mapa_fonte_saida": [{"fonte_inicio": round(a, 3), "fonte_fim": round(b, 3),
                                      "saida_inicio": round(so, 3)} for a, b, so in mapa]}
    (pasta / f"longo_j{n}.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  pronto: {final.name} · {total / 60:.1f} min · kills {n_kill}/{total_kills} · músicas {usadas}")
    return resumo


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        raise SystemExit(__doc__)
    alvo = float(a[a.index("--alvo-min") + 1]) if "--alvo-min" in a else 14.0
    main(a[0], int(a[1]), alvo)
