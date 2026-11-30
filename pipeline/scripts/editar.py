"""Edição automática de um projeto: Shorts, versões TikTok, vídeo longo e thumbnail.

Uso:
  .venv\\Scripts\\python.exe scripts\\editar.py <projeto>              (tudo)
  .venv\\Scripts\\python.exe scripts\\editar.py <projeto> --so-shorts
  .venv\\Scripts\\python.exe scripts\\editar.py <projeto> --so-longo

Precisa de: trabalho\\<projeto>\\momentos.json (detetar_jogadas.py) e transcricao.json (transcrever.py).
Textos editoriais (texto no topo dos Shorts, gancho, promessa, thumbnail) vêm de
trabalho\\<projeto>\\projeto.json — se não existir é criado com rascunhos para rever.

Regras aplicadas (CLAUDE.md): margens 5 s antes / 4 s depois; cortes com re-encode e seek preciso
(-ss grosso antes do -i + trim exato depois, nunca -c copy num corte); NVENC p5 qualidade constante;
primeiro frame verificado (nunca preto); Shorts de 15–30 s com o lance no primeiro segundo.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

import kit_hf

try:  # abertura com voz + multikill inteiro (07/11); se faltar, o caminho de antes
    import gancho_voz
except Exception:  # pragma: no cover
    gancho_voz = None

PASTA = Path(__file__).resolve().parent.parent
TRABALHO = PASTA / "trabalho"
SAIDA = PASTA / "saida"
MOLDURA = "0xFFD700"   # moldura da webcam; o main() troca pela cor do campeão (config\temas_kit.json)
TIKTOK = SAIDA / "tiktok"
MUSICA = PASTA / "recursos" / "musica"
LAYOUTS = json.loads((PASTA / "config" / "layouts.json").read_text(encoding="utf-8"))

FONTE = "C:/Windows/Fonts/impact.ttf" if Path("C:/Windows/Fonts/impact.ttf").exists() else "C:/Windows/Fonts/arialbd.ttf"
FONTE_FF = FONTE.replace(":", "\\:")
NVENC = ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "21", "-b:v", "0",
         "-maxrate", "25M", "-bufsize", "50M", "-pix_fmt", "yuv420p", "-r", "60"]
AUDIO = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]

N_SHORTS = 4
SHORT_MIN, SHORT_MAX, SHORT_TETO = 15.0, 30.0, 35.0  # teto: só se a jogada o exigir
FLASH = 1.5            # flash-forward do pico no início do Short (o lance no primeiro segundo)
LONGO_ALVO, LONGO_MAX = 9.5 * 60, 12 * 60
TIKTOK_MB = 9.5        # alvo < 10 MB

PALAVROES = r"\b(porra|caralho|arrombad\w*|merda|fdp|puta\w*|foda\w*|fodid\w*|cacete|buceta|viad\w*)\b"


def mmss(seg):
    seg = int(seg)
    return f"{seg // 60}:{seg % 60:02d}"


def ffmpeg(args, cwd):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + args, cwd=cwd,
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg falhou:\n{r.stderr[-2000:]}")


def duracao(ficheiro):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                        str(ficheiro)], capture_output=True, text=True)
    return float(r.stdout.strip())


def primeiro_frame_ok(ficheiro):
    """Regra: o vídeo nunca começa com ecrã preto."""
    cap = cv2.VideoCapture(str(ficheiro))
    ok, frame = cap.read()
    cap.release()
    return ok and frame.mean() > 20


def entrada(video, t):
    """Seek grosso antes do -i (rápido) — o corte exato é feito depois com trim (preciso, com re-encode)."""
    grosso = max(0.0, t - 8.0)
    return ["-ss", f"{grosso:.3f}", "-i", str(video)], t - grosso


# ---------------------------------------------------------------- projeto e textos

def carregar_projeto(pasta, info):
    f = pasta / "projeto.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    proj = {
        "_info": "Textos editoriais deste projeto. Revistos pelo Claude/Bruno antes de editar.",
        "campeao": "Veigar", "funcao": "ADC", "elo": "", "resultado": "", "serie": "Veigar ADC do Esmeralda ao Diamante",
        "episodio": None,
        "shorts": {}, "gancho": "OLHA ESSA JOGADA", "promessa": "", "thumb": "", "cta": "SE INSCREVE PRA ACOMPANHAR A SÉRIE",
    }
    f.write_text(json.dumps(proj, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  criado {f.relative_to(PASTA)} com rascunhos — rever os textos!")
    return proj


def falas_entre(transcricao, ini, fim, so_bruno=True):
    return [s for s in transcricao if s["fim"] > ini and s["inicio"] < fim and not (so_bruno and s["do_jogo"])]


def censurar(texto):
    return re.sub(PALAVROES, lambda m: m.group(0)[0] + "*" * (len(m.group(0)) - 1), texto, flags=re.I)


def escrever_ass(transcricao, ini, fim, deslocamento, destino, largura, altura, margem_baixo):
    """Legendas palavra-a-palavra em blocos de até 3 palavras (estilo Shorts).
    Corrigido a 06/11: o bloco parte-se em cada pausa > 0,5 s e cada palavra conta no máximo 0,9 s — o Whisper às vezes
    estica a última palavra por cima do silêncio, e "RAPAZ, RAPAZ, MEU" (uma fala com 10 s de jogo no meio) ficou 14,7 s
    parado na tela. No silêncio a legenda some."""
    blocos = []
    for s in falas_entre(transcricao, ini, fim):
        palavras = [w for w in s["palavras"] if ini <= w["i"] < fim] or []
        grupos = []
        for w in palavras:
            if grupos and len(grupos[-1]) < 3 and w["i"] - min(grupos[-1][-1]["f"], grupos[-1][-1]["i"] + 0.9) <= 0.5:
                grupos[-1].append(w)
            else:
                grupos.append([w])
        for grupo in grupos:
            texto = censurar(" ".join(w["p"] for w in grupo)).upper()
            a = deslocamento + grupo[0]["i"] - ini
            b = deslocamento + min(grupo[-1]["f"], grupo[-1]["i"] + 0.9, fim) - ini
            if texto.strip() and b > a:
                blocos.append((a, max(b, a + 0.35), texto))
    blocos.sort()
    blocos = [(a, min(b, blocos[k + 1][0]) if k + 1 < len(blocos) else b, t) for k, (a, b, t) in enumerate(blocos)]
    if not blocos:
        return False

    def ts(x):
        return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"

    linhas = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {largura}", f"PlayResY: {altura}", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        # visual do kit (03/11): Segoe UI Black com contorno fino no roxo do vazio, em vez do Arial Black com contorno grosso
        f"Style: Fala,Segoe UI Black,62,&H00FFFFFF,&H00FFFFFF,&H0018030B,&H8018030B,1,0,0,0,100,100,1,0,1,3.5,1.5,2,60,60,{margem_baixo},1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    linhas += [f"Dialogue: 0,{ts(a)},{ts(b)},Fala,,0,0,0,,{t}" for a, b, t in blocos]
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    return True


def texto_png(texto, destino, largura=1080, altura=1920, y=190, maximo=130, largura_util=960):
    """Texto do topo como imagem transparente: linhas centradas, 1.ª branca, seguintes amarelas."""
    im = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    linhas = texto.split("\n")
    tamanho = maximo
    while tamanho > 40:
        fonte = ImageFont.truetype(FONTE, tamanho)
        if max(d.textlength(l, font=fonte) for l in linhas) <= largura_util:
            break
        tamanho -= 4
    for k, linha in enumerate(linhas):
        w = d.textlength(linha, font=fonte)
        cor = (255, 255, 255) if k == 0 else (255, 215, 0)
        d.text(((largura - w) / 2, y), linha, font=fonte, fill=cor, stroke_width=9, stroke_fill=(0, 0, 0))
        y += int(tamanho * 1.08)
    im.save(destino)
    return y  # onde o texto acaba


# ---------------------------------------------------------------- seleção

def jogadas_manuais(proj, chave):
    """Jogadas confirmadas pelo editor (ex.: lidas no KDA). As margens são sempre aplicadas aqui:
    inicio = lance - 5 s no longo e - 2 s nos Shorts, fim = lance + 4 s (+ 'extra_depois' para apanhar a reação do Bruno).
    Shorts com 2 s (04/11, diretriz Gemini/Bruno): zero enrolação antes da jogada; o flash-forward já abre no pico."""
    antes = 2.0 if chave == "shorts_manuais" else 5.0
    saida = []
    for k, j in enumerate(proj.get(chave, []), 1):
        ini, fim = j["lance"]
        saida.append({
            "n": f"m{k}", "minuto": mmss(j.get("pico", ini)), "pico_s": j.get("pico", (ini + fim) / 2),
            "inicio_s": max(0.0, ini - antes - j.get("extra_antes", 0)), "fim_s": fim + 4.0 + j.get("extra_depois", 0),
            "pontuacao": 99.0, "terminou_em_morte": False, "topo": j.get("topo"), "nota": j.get("nota", ""),
            "flash": j.get("flash", True), "variante": j.get("variante", "A"), "cam": j.get("cam", True),
            "manter_morte": j.get("manter_morte", False), "no_fim": j.get("no_fim", False),
            "cam_grande": j.get("cam_grande", False),
        })
    return saida


def texto_multikill(mk):
    if mk["segundos"] >= 1:
        return f"{mk['tipo'].upper()}\nEM {round(mk['segundos'])} SEGUNDOS"
    return f"{mk['tipo'].upper()}!"


def escolher_shorts(momentos, n=N_SHORTS):
    """Prioridade: multikills (lidos no KDA) > kills > pontuação. Morte só é aceite se houve 2+ kills."""
    ordem = sorted(momentos, key=lambda m: (-((m.get("multikill") or {}).get("kills", 0)), -m.get("kills", 0),
                                            m["terminou_em_morte"], -m["pontuacao"]))
    escolhidos = []
    for m in ordem:
        m = dict(m)
        mk = m.get("multikill")
        if mk:  # o Short tem de apanhar o multikill inteiro, com as margens 5/4 s
            m["inicio_s"] = min(m["inicio_s"], mk["inicio_s"] - 5.0)
            m["fim_s"] = max(m["fim_s"], mk["fim_s"] + 4.0)
            m["topo"] = texto_multikill(mk)
            m["nota"] = f"{mk['tipo']}: {mk['kills']} kills em {mk['segundos']} s (lido no KDA)"
        if m["terminou_em_morte"] and m.get("kills", 0) < 2:
            continue
        principal = m["fim_s"] - m["inicio_s"]
        if principal + FLASH > SHORT_TETO:
            continue  # jogada demasiado longa para Short sem cortar as margens → vai para o vídeo longo
        if any(not (m["fim_s"] < e["inicio_s"] or m["inicio_s"] > e["fim_s"]) for e in escolhidos):
            continue
        escolhidos.append(m)
        if len(escolhidos) == n:
            break
    return escolhidos


def cortar_mortes(blocos, mortes, depois=3.0):
    """Regra de edição: nada de ecrãs de morte longos — o bloco acaba 3 s depois de a morte começar.
    'manter_morte' na jogada: o Bruno fala algo que vale a pena enquanto está morto (ou a morte detetada é falsa)."""
    for b in blocos:
        if b.get("manter_morte"):
            continue
        for m in mortes:
            if b["inicio_s"] < m["inicio_s"] < b["fim_s"]:
                b["fim_s"] = min(b["fim_s"], m["inicio_s"] + depois)
    return [b for b in blocos if b["fim_s"] - b["inicio_s"] >= 4]


def escolher_longo(momentos, partidas, obrigatorios=(), alvo=LONGO_ALVO):
    """Jogadas obrigatórias + melhores momentos até ~9,5 min, em ordem cronológica, sobreposições juntas."""
    candidatos = [dict(m) for m in obrigatorios]
    total = sum(m["fim_s"] - m["inicio_s"] for m in candidatos)
    for m in momentos:  # já vêm ordenados por pontuação
        if total >= alvo:
            break
        candidatos.append(dict(m))
        total += m["fim_s"] - m["inicio_s"]
    candidatos.sort(key=lambda m: m["inicio_s"])
    juntos = []
    for m in candidatos:
        if juntos and m["inicio_s"] <= juntos[-1]["fim_s"] + 2.0:
            j = juntos[-1]
            j["fim_s"] = max(j["fim_s"], m["fim_s"])
            j["manter_morte"] = j.get("manter_morte") or m.get("manter_morte")
            if m["pontuacao"] > j["pontuacao"]:  # a jogada manual (99) manda no pico e na nota (nome do capítulo)
                j["pico_s"], j["pontuacao"], j["nota"] = m["pico_s"], m["pontuacao"], m.get("nota", j.get("nota", ""))
        else:
            juntos.append(m)
    return juntos


# ---------------------------------------------------------------- Shorts

def render_short(video, layout, m, i, pasta, proj, transcricao, nome, cam=None):
    gx, gy, gw, gh = layout["jogo"]
    cam = cam if m.get("cam", True) else None
    if cam and layout["jogo"][1] == 0:  # horizontal: o jogo para acima da webcam do OBS (senão a cara aparece 2x)
        gh = layout["webcam"][1] - gy
    zw = int(gw * 0.72) // 2 * 2
    zx = gx + (gw - zw) // 2
    fg_h = int(round(1080 * gh / zw / 2)) * 2

    principal_ini, principal_fim = m["inicio_s"], m["fim_s"]
    # flash-forward (07/11): cobre o multikill inteiro e o início da reação do Bruno (voz nos 2 primeiros s); sem multikill
    # nem fala depois do lance fica 1,5 s centrado no pico, como antes. "flash_auto": false no Short desliga.
    fdur, flash_ini = FLASH, m["pico_s"] - FLASH / 2
    if m.get("flash", True) and m.get("flash_auto", True) and gancho_voz:
        try:
            flash_ini, fdur = gancho_voz.janela_flash_short(m["pico_s"], pasta, transcricao)
        except Exception as e:
            print(f"    janela do flash falhou ({str(e)[:120]}) — 1,5 s")
            fdur, flash_ini = FLASH, m["pico_s"] - FLASH / 2
    flash = fdur if m.get("flash", True) else 0.0  # experiência 1: variante sem flash-forward
    total = flash + principal_fim - principal_ini
    if total < SHORT_MIN:  # mais contexto antes (nunca menos margem)
        principal_ini = max(0.0, principal_ini - (SHORT_MIN - total))
    d1 = principal_fim - principal_ini

    in0, o0 = entrada(video, flash_ini)
    in1, o1 = entrada(video, principal_ini)
    extra = []
    if cam:  # mesmos tempos: a gravação da webcam começa junto com a principal
        inc1, oc1 = entrada(cam, principal_ini)
        inc0, oc0 = entrada(cam, flash_ini)
        extra = inc1 + (inc0 if flash else [])

    topo = m.get("topo") or f"{proj['campeao'].upper()} {proj['funcao']}"
    # visual do kit (03/11): título animado no tema do campeão, congelado no fim; card de multikill no segundo da Riot.
    # Se o kit falhar: o texto em Pillow de antes, sem card.
    topo_in, card = ["-loop", "1", "-i", f"topo_{i}.png"], None
    try:
        if not (proj.get("kit", True) and kit_hf.disponivel()):
            raise RuntimeError("kit desligado")
        pasta_t, fim_texto = kit_hf.titulo(pasta / "kit", f"short{i}", topo, proj["campeao"], 1080, 1920, y=110,
                                           kicker=f"{proj['campeao']} {proj['funcao']}",
                                           segura=proj.get("topo_fixo", True))  # 08/11: "topo_fixo": false → título só nos ~3,5 s (variante E)
        jobs = [pasta_t]
        riot = json.loads((pasta / "riot.json").read_text(encoding="utf-8")) if (pasta / "riot.json").exists() else {}
        desloc = desvio_riot(pasta, riot)
        multi = [e for e in riot.get("kills", []) if e.get("especial") == "KILL_MULTI"
                 and principal_ini + 1 < e["t"] + desloc < principal_fim - 2.5]
        if multi:
            e = multi[0]
            jobs.append(kit_hf.multikill(pasta / "kit", riot, e["t"], e["multikill"], f"{proj['campeao']} {proj['funcao']}"))
        webms = kit_hf.renderizar(jobs)
        topo_in = ["-c:v", "libvpx-vp9", "-i", str(webms[0])]
        if multi:
            card = (str(webms[1]), flash + multi[0]["t"] + desloc - principal_ini + 0.4)
    except Exception as e:
        print(f"    kit no Short {i} falhou ({str(e)[:200]}) — texto antigo")
        fim_texto = texto_png(topo, pasta / f"topo_{i}.png")
    fg_y = max(470, fim_texto + 30)
    tem_cam = "webcam" in layout
    margem_leg = 1920 - (fg_y + fg_h) + 40 if tem_cam else 400
    tem_leg = escrever_ass(transcricao, principal_ini, principal_fim, flash, pasta / f"short_{i}.ass",
                           1080, 1920, margem_leg)

    f = (f"[1:v]trim=start={o1:.3f}:duration={d1:.3f},setpts=PTS-STARTPTS[mv];"
         f"[1:a]atrim=start={o1:.3f}:duration={d1:.3f},asetpts=PTS-STARTPTS[ma];")
    if flash:
        f += (f"[0:v]trim=start={o0:.3f}:duration={fdur:.3f},setpts=PTS-STARTPTS[fv];"
              f"[0:a]atrim=start={o0:.3f}:duration={fdur:.3f},asetpts=PTS-STARTPTS[fa];"
              f"[fv][fa][mv][ma]concat=n=2:v=1:a=1[cv][ca];")
    else:
        f += "[mv]null[cv];[ma]anull[ca];[0:v]nullsink;[0:a]anullsink;"
    f += (f"[cv]split={3 if tem_cam else 2}[c1][c2]{'[c3]' if tem_cam else ''};"
         f"[c1]crop={gw}:{gh}:{gx}:{gy},scale=-2:1920,crop=1080:1920,boxblur=25:2,eq=brightness=-0.12[bg];"
         f"[c2]crop={zw}:{gh}:{zx}:{gy},scale=1080:{fg_h}:flags=lanczos[fg];"
         f"[bg][fg]overlay=0:{fg_y}[b1];")
    ultimo = "b1"
    if cam:  # experiência: webcam gravada à parte (Source Record) — cara grande, a toda a largura, por baixo do jogo
        f += (f"[3:v]trim=start={oc1:.3f}:duration={d1:.3f},setpts=PTS-STARTPTS[cm];"
              + (f"[4:v]trim=start={oc0:.3f}:duration={fdur:.3f},setpts=PTS-STARTPTS[cf];[cf][cm]concat=n=2:v=1:a=0[cc];"
                 if flash else "[cm]null[cc];")
              + f"[c3]nullsink;[cc]scale=1080:-2,pad=iw:ih+6:0:3:{MOLDURA}[cam];"
              f"[b1][cam]overlay=0:{fg_y + fg_h + 20}[b2];")
        ultimo = "b2"
    elif tem_cam:
        cx, cy, cw, ch = layout.get("rosto") or layout["webcam"]
        f += (f"[c3]crop={cw}:{ch}:{cx}:{cy},scale=600:-2,pad=iw+6:ih+6:3:3:{MOLDURA}[cam];"
              f"[b1][cam]overlay=(W-w)/2:{fg_y + fg_h + 30}[b2];")
        ultimo = "b2"
    if topo_in[0] == "-loop":
        f += f"[{ultimo}][2:v]overlay=0:0:shortest=1"
    else:  # WebM de 1,3 s: o último frame fica parado até ao fim
        f += f"[2:v]tpad=stop_mode=clone:stop_duration=120[tp];[{ultimo}][tp]overlay=0:0:shortest=1"
    if card:  # card 840 px centrado, logo abaixo do título (no webm o card está em x=70, y=200)
        k_card = 3 + extra.count("-i")
        extra += ["-c:v", "libvpx-vp9", "-i", card[0]]
        f += (f"[tc];[{k_card}:v]setpts=PTS-STARTPTS+{card[1]:.3f}/TB[mk];"
              f"[tc][mk]overlay={(1080 - 840) // 2 - 70}:{fg_y + 30 - 200}:eof_action=pass")
    f += f",subtitles=short_{i}.ass[v]" if tem_leg else "[v]"

    saida = SAIDA / f"{nome}.mp4"
    ffmpeg(in0 + in1 + topo_in + extra + ["-filter_complex", f, "-map", "[v]", "-map", "[ca]"]
           + NVENC + AUDIO + ["-shortest"] +
           ["-movflags", "+faststart", str(saida)], cwd=pasta)
    if not primeiro_frame_ok(saida):
        raise RuntimeError(f"{saida.name} começa com ecrã preto — corte rejeitado")
    falas = " ".join(censurar(s["texto"]) for s in falas_entre(transcricao, principal_ini, principal_fim))
    return {"tipo": "short", "ficheiro": str(saida.relative_to(PASTA)), "duracao_s": round(duracao(saida), 1),
            "momento": m["n"], "minuto": m["minuto"], "corte": [round(principal_ini, 1), round(principal_fim, 1)],
            "texto_topo": topo, "nota": m.get("nota", ""), "legendas": tem_leg, "fala_do_bruno": falas,
            "variante": m.get("variante", "A")}


def versao_tiktok(short, nome, pasta):
    """Mesmo Short com bitrate ajustado para < 10 MB + capa (frame do pico, nunca preto)."""
    TIKTOK.mkdir(parents=True, exist_ok=True)
    origem = PASTA / short["ficheiro"]
    dur = duracao(origem)
    destino = TIKTOK / f"{nome}.mp4"
    alvo = TIKTOK_MB
    for _ in range(4):
        kbps_video = int(alvo * 8192 / dur - 128)
        ffmpeg(["-i", str(origem), "-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-b:v", f"{kbps_video}k",
                "-maxrate", f"{int(kbps_video * 1.3)}k", "-bufsize", f"{kbps_video * 2}k", "-multipass", "fullres",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(destino)], cwd=pasta)
        mb = destino.stat().st_size / 1024 / 1024
        if mb < 10:
            break
        alvo *= 0.88
    capa = TIKTOK / f"{nome}_capa.jpg"
    ffmpeg(["-ss", str(FLASH / 2), "-i", str(origem), "-frames:v", "1", "-q:v", "2", str(capa)], cwd=pasta)
    return {"ficheiro": str(destino.relative_to(PASTA)), "mb": round(mb, 2), "capa": str(capa.relative_to(PASTA))}


# ---------------------------------------------------------------- vídeo longo

def _filtro_longo(layout, zoom, rotulo=None):
    """Zona do jogo em 1920x1080 (+ webcam no canto se a gravação for vertical)."""
    gx, gy, gw, gh = layout["jogo"]
    zw, zh = int(gw / zoom) // 2 * 2, int(gh / zoom) // 2 * 2
    f = f"crop={zw}:{zh}:{gx + (gw - zw) // 2}:{gy + (gh - zh) // 2},scale=1920:1080:flags=lanczos,setsar=1"
    if rotulo:
        f += (f",drawtext=fontfile='{FONTE_FF}':text='{rotulo}':fontsize=44:fontcolor=white:borderw=4:"
              f"bordercolor=black:x=(w-text_w)/2:y=24")
    return f


def render_clip_longo(video, layout, ini, fim, pico, destino, pasta, zoom=1.0, camara_lenta=False,
                      rotulo=None, texto_grande=None, sobrepor=(), cam_grande=None, fade_in=0.0, fade_out=0.0):
    """Um bloco do vídeo longo. Câmara lenta curta (0,5x durante 1,2 s) no pico, se pedido.
    sobrepor: [(png 1920x1080 transparente, de_s, ate_s)] — painel da build e avisos de item (build_card.py);
    {"webm": ...} — cards e transições do kit (kit_hf.py), WebM com transparência a começar em "de" (e a partir
    do segundo "desde" do próprio WebM: a 2.ª metade de uma transição abre o bloco seguinte).
    fade_in/fade_out: o som desce/sobe nas junções com transição (o salto de volume tornava o corte mais seco).
    cam_grande: ficheiro CAM_ — o Bruno a falar com o público ocupa o centro, o jogo/lobby fica desfocado atrás."""
    tem_cam_separada = layout.get("webcam") and layout["jogo"][1] > 0  # vertical: webcam fora do jogo
    inp, o = entrada(video, ini)
    d = fim - ini
    base = _filtro_longo(layout, zoom, rotulo)
    if camara_lenta and ini + 1 < pico < fim - 1:
        a, b = pico - 0.6 - ini + o, pico + 0.6 - ini + o
        f = (f"[0:v]trim=start={o:.3f}:end={a:.3f},setpts=PTS-STARTPTS[v1];"
             f"[0:a]atrim=start={o:.3f}:end={a:.3f},asetpts=PTS-STARTPTS[a1];"
             f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=2*(PTS-STARTPTS)[v2];"
             f"[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS,atempo=0.5[a2];"
             f"[0:v]trim=start={b:.3f}:end={o + d:.3f},setpts=PTS-STARTPTS[v3];"
             f"[0:a]atrim=start={b:.3f}:end={o + d:.3f},asetpts=PTS-STARTPTS[a3];"
             f"[v1][a1][v2][a2][v3][a3]concat=n=3:v=1:a=1[cv][ca];")
    else:
        f = (f"[0:v]trim=start={o:.3f}:duration={d:.3f},setpts=PTS-STARTPTS[cv];"
             f"[0:a]atrim=start={o:.3f}:duration={d:.3f},asetpts=PTS-STARTPTS[ca];")
    if tem_cam_separada:
        cx, cy, cw, ch = layout.get("rosto") or layout["webcam"]
        f += (f"[cv]split[g][c];[g]{base}[jogo];[c]crop={cw}:{ch}:{cx}:{cy},scale=400:-2,pad=iw+6:ih+6:3:3:{MOLDURA}[cam];"
              f"[jogo][cam]overlay=24:110")
    elif cam_grande:
        f += f"[cv]{base},boxblur=20:2,eq=brightness=-0.3[fundo];[fundo][camg]overlay=(W-w)/2:(H-h)/2"
    else:
        f += f"[cv]{base}"
    if texto_grande:
        (pasta / "texto_grande.txt").write_text(texto_grande, encoding="utf-8")
        f += (f",drawtext=fontfile='{FONTE_FF}':textfile=texto_grande.txt:fontsize=84:fontcolor=white:borderw=7:"
              f"bordercolor=black:x=(w-text_w)/2:y=h*0.66:enable='lt(t,3.5)'")  # terço de baixo (07/11), não ao centro
    extra, ultimo, sons, k = [], "v0", [], 0
    f += "[v0]"
    for s in sobrepor:
        k += 1
        if isinstance(s, dict) and s.get("webm"):  # kit: card/transição já renderizado com alfa
            extra += ["-c:v", "libvpx-vp9"] + (["-ss", f"{s['desde']:.3f}"] if s.get("desde") else []) + ["-i", s["webm"]]
            # cards descem quando a webcam vertical está no canto de cima (overlay 24:110); transições ocupam a tela toda
            dy = 250 if s.get("card") and tem_cam_separada else 0
            f += (f";[{k}:v]setpts=PTS-STARTPTS+{s['de']:.3f}/TB[o{k}];"
                  f"[{ultimo}][o{k}]overlay=0:{dy}:eof_action=pass[v{k}]")
            ultimo = f"v{k}"
            if s.get("som"):
                k += 1
                extra += ["-i", s["som"]]
                ms = int(max(0.0, s.get("som_de", s["de"])) * 1000)
                f += f";[{k}:a]adelay={ms}|{ms}[s{k}]"
                sons.append(f"[s{k}]")
            continue
        if isinstance(s, dict):  # animação (animacoes.py): PNGs a 60 fps + som, a começar em s["de"]
            extra += ["-framerate", "60", "-i", str(Path(s["dir"]) / "f_%03d.png")]
            f += (f";[{k}:v]setpts=PTS-STARTPTS+{s['de']:.3f}/TB[o{k}];"
                  f"[{ultimo}][o{k}]overlay={s['x']}:{s['y']}:eof_action=pass[v{k}]")
            som = Path(s["dir"]) / "som.wav"
            if som.exists():
                k += 1
                extra += ["-i", str(som)]
                ms = int(s["de"] * 1000)
                f += f";[{k}:a]adelay={ms}|{ms},volume=0.45[s{k}]"
                sons.append(f"[s{k}]")
            ultimo = f"v{k - 1}" if som.exists() else f"v{k}"
        else:
            png, a, b = s
            extra += ["-loop", "1", "-i", str(png)]
            f += (f";[{k}:v]format=rgba,fade=in:st={a:.2f}:d=0.3:alpha=1,fade=out:st={b - 0.3:.2f}:d=0.3:alpha=1[o{k}]"
                  f";[{ultimo}][o{k}]overlay=0:0:shortest=1:enable='between(t,{a:.2f},{b:.2f})'[v{k}]")
            ultimo = f"v{k}"
    if cam_grande and not tem_cam_separada:  # entra depois das sobreposições: índice = nº de entradas já postas
        inc, oc = entrada(cam_grande, ini)
        extra += inc
        f += (f";[{k + 1}:v]trim=start={oc:.3f}:duration={d:.3f},setpts=PTS-STARTPTS,scale=1440:-2,"
              f"pad=iw+6:ih+6:3:3:{MOLDURA}[camg]")
    audio = "[ca]"
    if fade_in or fade_out:
        fl = ([f"afade=t=in:st=0:d={fade_in:.2f}"] if fade_in else []) + \
             ([f"afade=t=out:st={max(0.0, d - fade_out):.3f}:d={fade_out:.2f}"] if fade_out else [])
        f += f";[ca]{','.join(fl)}[caf]"
        audio = "[caf]"
    if sons:  # efeitos por baixo do jogo/voz, sem baixar o volume do resto
        f += f";{audio}{''.join(sons)}amix=inputs={len(sons) + 1}:duration=first:normalize=0[am]"
        audio = "[am]"
    ffmpeg(inp + extra + ["-filter_complex", f, "-map", f"[{ultimo}]", "-map", audio] + NVENC + AUDIO + [str(destino)],
           cwd=pasta)


def fazer_gancho(video, layout, proj, pasta, pasta_l, melhor, titulos, cam):
    """Gancho do longo: o clip de sempre + (07/11) garantia de voz nos 2 primeiros s. Devolve (ficheiro, aviso|None, detalhes).
    Se a parte nova falhar, devolve o gancho como estava (sem voz) e diz-o."""
    g = pasta_l / "00_gancho.mp4"
    render_clip_longo(video, layout, melhor["g_ini"], melhor["g_fim"], melhor["pico_s"], g, pasta,
                      texto_grande=None if "gancho" in titulos else proj.get("gancho") or None,
                      sobrepor=[{"webm": titulos["gancho"], "de": 0.0}] if "gancho" in titulos else ())
    if not gancho_voz:
        return g, None, {}
    try:
        return gancho_voz.garantir(video, cam, layout, proj, pasta, g, melhor["g_ini"], melhor["g_fim"], MOLDURA, NVENC, AUDIO,
                                   ffmpeg)
    except Exception as e:
        print(f"    voz do gancho falhou ({str(e)[:200]}) — gancho como estava")
        return g, "⚠️ gancho: a garantia de voz falhou, ver o terminal", {"erro": str(e)[:200]}


def cartao_final(video, layout, t, texto, destino, pasta, seg=6.0, webm=None):
    """Ecrã final: último frame desfocado + chamada para inscrição (webm: título animado do kit por cima)."""
    gx, gy, gw, gh = layout["jogo"]
    png = pasta / "cartao.png"
    ffmpeg(["-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", "-vf",
            f"crop={gw}:{gh}:{gx}:{gy},scale=1920:1080,boxblur=20:2,eq=brightness=-0.25", str(png)], cwd=pasta)
    if webm:
        ffmpeg(["-loop", "1", "-t", str(seg), "-i", str(png), "-c:v", "libvpx-vp9", "-i", webm, "-f", "lavfi", "-t", str(seg),
                "-i", "anullsrc=r=48000:cl=stereo", "-filter_complex",
                "[0:v]fps=60,format=yuv420p[b];[1:v]tpad=stop_mode=clone:stop_duration=10[t];"
                "[b][t]overlay=0:0:shortest=1,format=yuv420p[v]",
                "-map", "[v]", "-map", "2:a", "-shortest"] + NVENC + AUDIO + [str(destino)], cwd=pasta)
        return
    im = Image.open(png).convert("RGB")
    d = ImageDraw.Draw(im)
    fonte = ImageFont.truetype(FONTE, 96)
    caixa = d.multiline_textbbox((0, 0), texto, font=fonte, align="center", spacing=20)
    x, y = (1920 - caixa[2]) // 2, (1080 - caixa[3]) // 2
    d.multiline_text((x, y), texto, font=fonte, fill="white", align="center", spacing=20, stroke_width=6, stroke_fill="black")
    im.save(png)
    ffmpeg(["-loop", "1", "-t", str(seg), "-i", str(png), "-f", "lavfi", "-t", str(seg), "-i",
            "anullsrc=r=48000:cl=stereo", "-vf", "fps=60,format=yuv420p", "-shortest"] + NVENC + AUDIO + [str(destino)],
           cwd=pasta)


def desvio_riot(pasta, riot):
    """Tempo na gravação = tempo de jogo da Riot + desvio. A hora de início da Riot falha ~2–3 s; os kills lidos no
    HUD (kda.json) dão o desvio certo: mediana de (kill no HUD − mesmo kill na Riot)."""
    base = riot.get("inicio_jogo_na_gravacao_s", 0)
    kda = pasta / "kda.json"
    kills_riot = [k["t"] for k in riot.get("kills", []) if "vitima" in k]
    if not kda.exists() or not kills_riot:
        return base
    hud = json.loads(kda.read_text(encoding="utf-8")).get("kills", [])
    difs = sorted(min(hud, key=lambda h: abs(h - (r + base))) - r for r in kills_riot if hud)
    difs = [d for d in difs if abs(d - base) < 10]  # kill que o HUD não apanhou não conta
    return difs[len(difs) // 2] if difs else base


def com_compras(blocos, compras, antes=1.5, depois=3.7):
    """Cada compra de item entra no vídeo: se cair fora dos blocos, junta um bloco curto à volta dela
    (a animação começa 1,5 s depois do início, no segundo da compra). Blocos que se tocam são juntados."""
    novos = [dict(b) for b in blocos]
    for t in compras:
        if not any(b["inicio_s"] <= t and t + depois <= b["fim_s"] for b in novos):
            novos.append({"inicio_s": t - antes, "fim_s": t + depois, "pico_s": t, "pontuacao": 0, "nota": "item"})
    novos.sort(key=lambda b: b["inicio_s"])
    juntos = []
    for b in novos:
        if juntos and b["inicio_s"] <= juntos[-1]["fim_s"] + 0.5:
            juntos[-1]["fim_s"] = max(juntos[-1]["fim_s"], b["fim_s"])
        else:
            juntos.append(b)
    return juntos


def plano_kit(blocos, riot, desloc, avisos, proj, pasta_l, inicio_partida):
    """Camada do kit (kit_hf.py) por cima dos blocos — SOMA ao resto (pedido do Bruno, 03/11). Devolve
    ({nº do bloco: [sobreposições webm]}, {nº do bloco: (fade_in, fade_out)}, {índices dos avisos que o kit mostra}).
    Edição leve: transição curta por defeito, completa só em saltos grandes e espaçadas; card só em multikill;
    a ida à base com item grande ganha o card novo (a animação antiga fica para quando o kit falha)."""
    pasta_kit = pasta_l.parent / "kit"  # fora de longo\ (apagada a cada edição): o cache dos renders sobrevive
    jogo = lambda t: t - desloc
    dur = [b["fim_s"] - b["inicio_s"] for b in blocos]
    def bloco_de(t):
        return next((k for k, b in enumerate(blocos) if b["inicio_s"] <= t < b["fim_s"]), None)
    paineis = [(t, t + 9.0) for t in proj.get("build_s", [])]
    ocupado = {}  # bloco → [(de, ate)] já tomados por cards (para não empilhar dois no mesmo canto)
    def livre(k, a, ate):
        t = blocos[k]["inicio_s"] + a
        if any(p0 - 0.5 < t + (ate - a) and t < p1 + 0.5 for p0, p1 in paineis):
            return False
        return all(ate <= o0 or a >= o1 for o0, o1 in ocupado.get(k, []))
    jobs = []  # (bloco, pasta, sobreposição sem o webm)
    kicker = f"{proj.get('campeao', riot['campeao'])} {proj.get('funcao', '')}".strip()
    # 1. multikills que a Riot marcou (KILL_MULTI): card 0,4 s depois do último kill
    for e in riot.get("kills", []):
        if e.get("especial") != "KILL_MULTI":
            continue
        r = e["t"] + desloc
        k = bloco_de(r)
        if k is None or blocos[k]["fim_s"] - r < 2.5:
            continue
        a = r - blocos[k]["inicio_s"] + 0.4
        if livre(k, a, a + 5):
            ocupado.setdefault(k, []).append((a, a + 5))
            jobs.append((k, kit_hf.multikill(pasta_kit, riot, e["t"], e["multikill"], kicker), {"de": a, "card": True}))
    # 2. idas à base: avisos de item comprados na mesma visita (≤ 30 s) num só card
    tratados, grupos = set(), []
    for i, (av, t) in enumerate(avisos):
        if grupos and t - grupos[-1][-1][1] <= 30:
            grupos[-1].append((i, t))
        else:
            grupos.append([(i, t)])
    for g in grupos:
        k = bloco_de(g[0][1])
        if k is None:
            continue
        a = g[0][1] - blocos[k]["inicio_s"]
        if not livre(k, a, a + 5):
            continue  # fica a animação antiga
        # build.json guarda o nome do item; o id sai da compra da Riot no mesmo segundo
        grandes = [c["item"] for i, _ in g for c in kit_hf.compras_limpas(riot)
                   if abs(c["t"] - avisos[i][0]["t_jogo"]) < 0.6 and c["item"] not in (2003, 2055, 3340, 3363, 3364)][:3]
        if not grandes:
            continue
        ocupado.setdefault(k, []).append((a, a + 5))
        t0 = avisos[g[0][0]][0]["t_jogo"]
        t1 = avisos[g[-1][0]][0]["t_jogo"]
        jobs.append((k, kit_hf.base(pasta_kit, riot, grandes, t0 - 20, t1 + 20, t0), {"de": a, "card": True}))
        tratados.update(i for i, _ in g)
    # 3. transições entre blocos da partida (não no gancho nem antes do jogo começar)
    fades, video_t, ultima_completa = {}, 0.0, -999.0
    pasta_kit.mkdir(parents=True, exist_ok=True)
    som = str(kit_hf.whoosh(pasta_kit / "whoosh.wav"))
    for k in range(1, len(blocos)):
        video_t += dur[k - 1]
        ant, cur = blocos[k - 1], blocos[k]
        salto = cur["inicio_s"] - ant["fim_s"]
        if salto < 6 or ant["pico_s"] < inicio_partida or cur["pico_s"] < inicio_partida:
            continue
        completa = salto >= 150 and video_t - ultima_completa >= 120
        card = completa and livre(k, 1.3, 4.6)
        pasta_t, corte, d_t = kit_hf.transicao(pasta_kit, riot, jogo(ant["fim_s"]), jogo(cur["inicio_s"]),
                                               curto=not completa, card=card)
        if completa:
            ultima_completa = video_t
            if card:
                ocupado.setdefault(k, []).append((1.3, 4.6))
        de = max(0.0, dur[k - 1] - corte)
        jobs.append((k - 1, pasta_t, {"de": de, "som": som, "som_de": de}))
        jobs.append((k, pasta_t, {"de": 0.0, "desde": corte}))
        fades[k - 1] = (fades.get(k - 1, (0.0, 0.0))[0], 0.3)
        fades[k] = (0.35, fades.get(k, (0.0, 0.0))[1])
    unicas = list(dict.fromkeys(p for _, p, _ in jobs))  # a mesma transição serve aos dois blocos
    webms = dict(zip(unicas, kit_hf.renderizar(unicas)))
    extras = {}
    for k, p, s in jobs:
        extras.setdefault(k, []).append(dict(s, webm=str(webms[p])))
    return extras, fades, tratados


def plano_longo(info, proj, pasta):
    """Que trechos da gravação entram no longo e por que ordem (sem renderizar nada). Também o usa o legendas.py,
    para pôr cada fala no segundo certo do vídeo editado."""
    momentos, partidas = info["momentos"], info["partidas"]
    # sem jogadas escolhidas à mão: todos os momentos com kills lidos no KDA entram no vídeo longo
    obrigatorios = jogadas_manuais(proj, "jogadas_longo") or [
        dict(m, nota=(m["multikill"]["tipo"].upper() if m.get("multikill") else f"{m['kills']} kill(s)"))
        for m in momentos if m.get("kills")]
    # 'no_fim': fala fora da ordem do jogo, posta depois do resultado (ex.: o agradecimento e o pedido de inscritos
    # que o Bruno grava no carregamento — no início do longo faria o público sair antes da 1.ª jogada)
    fim_falas = [m for m in obrigatorios if m.get("no_fim")]
    obrigatorios = [m for m in obrigatorios if not m.get("no_fim")]
    # as sobreposições e os cortes nas mortes comem ~20 %: 'longo_alvo_min' no projeto compensa (8:00 = anúncios a meio)
    alvo = proj.get("longo_alvo_min", LONGO_ALVO / 60) * 60
    blocos = cortar_mortes(escolher_longo(momentos, partidas, obrigatorios, alvo), info.get("mortes", []))
    # build na tela (build_card.py): painel no instante 'build_s' do projeto + animação "NOVO ITEM" no segundo exato
    # da compra (pedido do Bruno, 01/11: antes aparecia no bloco seguinte e parecia aleatória)
    build = json.loads((pasta / "build.json").read_text(encoding="utf-8")) if (pasta / "build.json").exists() else {}
    riot = json.loads((pasta / "riot.json").read_text(encoding="utf-8")) if (pasta / "riot.json").exists() else {}
    desloc = desvio_riot(pasta, riot)
    avisos = [(a, a["t_jogo"] + desloc) for a in build.get("itens", [])]
    blocos = com_compras(blocos, [t for _, t in avisos])
    melhor = dict((jogadas_manuais(proj, "shorts_manuais") or obrigatorios or momentos)[0])
    melhor["g_ini"], melhor["g_fim"] = janela_gancho(melhor["pico_s"], pasta)
    inicio_partida = partidas[0]["inicio_s"] if partidas else 0
    return blocos, fim_falas, melhor, inicio_partida, build, riot, desloc, avisos


def janela_gancho(pico, pasta):
    """Gancho = o lance + a reação do Bruno (diagnóstico de 06/11: o gancho de 3,5 s era mudo e cortava antes de se
    perceber a jogada; o 1.º vídeo perdia 39 % aos 0:19). Sem fala perto do lance: os 3,5 s de antes."""
    if gancho_voz:  # 07/11: lance = multikill → do 1.º kill (−1,5 s) até ao último + reação, nunca a meio da luta
        try:
            j = gancho_voz.janela_multikill(pico, pasta)
            if j:
                return j
        except Exception as e:
            print(f"    janela do multikill falhou ({str(e)[:120]}) — janela de antes")
    ini, fim = pico - 2.0, pico + 1.75
    tr = pasta / "transcricao.json"
    if tr.exists():
        # segmentos > 30 s são alucinações do Whisper (06/11 23:00: um de 1200 s) — não contam
        for s in falas_entre(json.loads(tr.read_text(encoding="utf-8"))["segmentos"], pico - 1.5, pico + 5.0):
            if s["fim"] - s["inicio"] <= 30:
                fim = max(fim, min(s["fim"] + 0.3, pico + 6.0))
    return ini, fim


def mapa_longo(blocos, fim_falas, melhor, partidas):
    """[(nome do ficheiro, início, fim na gravação)] pela ordem do vídeo; o cartão final não tem fala (None)."""
    m = [("00_gancho.mp4", melhor.get("g_ini", melhor["pico_s"] - 1.75), melhor.get("g_fim", melhor["pico_s"] + 1.75))]
    m += [(f"{k:02d}.mp4", b["inicio_s"], b["fim_s"]) for k, b in enumerate(blocos, 1)]
    if partidas and (not blocos or blocos[-1]["fim_s"] < partidas[-1]["fim_s"] - 8):
        m.append(("98_resultado.mp4", partidas[-1]["fim_s"] - 8, partidas[-1]["fim_s"]))
    m += [(f"98_fala_{k}.mp4", b["inicio_s"], b["fim_s"]) for k, b in enumerate(fim_falas, 1)]
    return m + [("99_cartao.mp4", None, None)]


def render_longo(video, layout, info, proj, pasta, nome, cam=None):
    momentos, partidas = info["momentos"], info["partidas"]
    blocos, fim_falas, melhor, inicio_partida, build, riot, desloc, avisos = plano_longo(info, proj, pasta)
    pasta_l = pasta / "longo"
    if pasta_l.exists():
        shutil.rmtree(pasta_l)
    pasta_l.mkdir()
    ficheiros = []
    # camada do kit (cards e transições no tema do campeão). 'kit': false no projeto desliga; se falhar, sai como antes
    extras, fades, do_kit = {}, {}, set()
    if riot and proj.get("kit", True) and kit_hf.disponivel():
        try:
            print("  Kit: a renderizar cards e transições...")
            extras, fades, do_kit = plano_kit(blocos, riot, desloc, avisos, proj, pasta_l, inicio_partida)
        except Exception as e:
            print(f"  Kit falhou ({str(e)[:300]}) — o longo segue sem a camada nova")
            extras, fades, do_kit = {}, {}, set()

    # títulos no visual do kit (gancho, promessa, cartão final); sem kit: o texto branco com contorno de antes
    titulos = {}
    if riot and proj.get("kit", True) and kit_hf.disponivel():
        try:
            kicker = f"{proj['campeao']} {proj['funcao']}"
            pedidos = {}
            if proj.get("gancho"):  # no topo, não no centro: o centro é o campeão a fazer a jogada (06/11)
                pedidos["gancho"] = kit_hf.titulo(pasta / "kit", "gancho", proj["gancho"], proj["campeao"], kicker=kicker,
                                                  y=20, dur=min(3.5, melhor["g_fim"] - melhor["g_ini"]), fonte_max=92)[0]
            if proj.get("promessa"):  # terço de baixo: no bloco 1 o centro pode ser a webcam grande
                pedidos["promessa"] = kit_hf.titulo(pasta / "kit", "promessa", proj["promessa"], proj["campeao"], y=690,
                                                    dur=4.0, fonte_max=78)[0]
            pedidos["cta"] = kit_hf.titulo(pasta / "kit", "cta", proj.get("cta") or "SE INSCREVE PRA ACOMPANHAR A SÉRIE",
                                           proj["campeao"], kicker="bruntosta", dur=6.0, fonte_max=96)[0]
            titulos = {k: str(w) for k, w in zip(pedidos, kit_hf.renderizar(list(pedidos.values())))}
        except Exception as e:
            print(f"  Títulos do kit falharam ({str(e)[:200]}) — texto antigo")
            titulos = {}

    # 1. gancho: o melhor momento primeiro (flash-forward com a reação do Bruno, 3,75–8 s)
    g, aviso_gancho, det_gancho = fazer_gancho(video, layout, proj, pasta, pasta_l, melhor, titulos, cam)
    print(f"    gancho {melhor['g_ini']:.1f}–{melhor['g_fim']:.1f} s · {det_gancho.get('acao', '')}")
    ficheiros.append(g)
    def animado(cfg, de):  # animação (moedas, página de runas) se existir; senão a imagem fixa de antes
        return dict(cfg, dir=str(pasta / cfg["dir"]), de=de)
    # 2. atos: momentos em ordem, minuto da partida no topo. Sem zoom (cortava o KDA e o ouro do HUD) e sem
    # câmara lenta (a 0,5x parecia o vídeo a engasgar antes dos kills) — pedido do Bruno, 31/10.
    for k, b in enumerate(blocos, 1):
        destino = pasta_l / f"{k:02d}.mp4"
        minuto = max(0, int((b["pico_s"] - inicio_partida) // 60))
        texto = proj.get("promessa") if k == 1 and proj.get("promessa") else None
        sobrepor, livre = [], 0.0
        if texto and "promessa" in titulos:
            sobrepor.append({"webm": titulos["promessa"], "de": 0.3})
            texto = None
        for t in (proj.get("build_s", []) if build else []):  # lista de instantes na gravação
            if b["inicio_s"] <= t < b["fim_s"]:
                a = t - b["inicio_s"]
                sobrepor.append(animado(build["anim_painel"], a) if build.get("anim_painel")
                                else (pasta / build["painel"], a, a + 9))
                livre = a + 9
        # imagens feitas pelo Bruno (ex.: arte da build no Gemini, imagens\<projeto>\) em tela cheia no instante 's'
        for img in proj.get("imagens_longo", []):
            if b["inicio_s"] <= img["s"] < b["fim_s"]:
                a = img["s"] - b["inicio_s"]
                sobrepor.append((PASTA / img["png"], a, a + img.get("dur", 7.0)))
                livre = a + img.get("dur", 7.0)
        lado = []  # fins das animações de item já postas: comprados quase juntos ficam lado a lado
        for i_av, (av, t) in enumerate(avisos):
            if not b["inicio_s"] <= t < b["fim_s"] or i_av in do_kit:  # o kit já mostra esta ida à base
                continue
            a = t - b["inicio_s"]  # no segundo da compra
            dur = av["anim"]["dur"] if av.get("anim") else 4.5
            col = sum(1 for fim in lado if fim > a)
            lado.append(a + dur)
            if av.get("anim"):
                cfg = dict(av["anim"], x=av["anim"]["x"] + 620 * col)
                if a < livre:  # o painel da build está nesse lugar: o item vai para o lado
                    cfg["x"] += 600
                sobrepor.append(animado(cfg, a))
            else:
                sobrepor.append((pasta / av["png"], a, a + 4.5))
        antes_do_jogo = b["pico_s"] < inicio_partida  # seleção/carregamento: sem "0 MIN" no topo
        fi, fo = fades.get(k - 1, (0.0, 0.0))
        render_clip_longo(video, layout, b["inicio_s"], b["fim_s"], b["pico_s"], destino, pasta,
                          # sem "N MIN" no topo (03/11): o relógio do HUD já mostra e as transições contam os saltos
                          rotulo=None, texto_grande=texto,
                          sobrepor=sobrepor + extras.get(k - 1, []), cam_grande=cam if b.get("cam_grande") else None,
                          fade_in=fi, fade_out=fo)
        ficheiros.append(destino)
    # 3. resultado: explosão do Nexus (fim da partida)
    if partidas:
        fim = partidas[-1]["fim_s"]
        if not blocos or blocos[-1]["fim_s"] < fim - 8:
            r = pasta_l / "98_resultado.mp4"
            render_clip_longo(video, layout, fim - 8, fim, fim - 4, r, pasta, zoom=1.0)
            ficheiros.append(r)
    for k, b in enumerate(fim_falas, 1):
        destino = pasta_l / f"98_fala_{k}.mp4"
        render_clip_longo(video, layout, b["inicio_s"], b["fim_s"], b["pico_s"], destino, pasta, rotulo=None,
                          cam_grande=cam if b.get("cam_grande") else None)
        ficheiros.append(destino)
    # 4. chamada para inscrição ligada à série
    c = pasta_l / "99_cartao.mp4"
    cartao_final(video, layout, partidas[-1]["fim_s"] - 1 if partidas else melhor["pico_s"],
                 proj.get("cta") or "SE INSCREVE PRA ACOMPANHAR A SÉRIE", c, pasta, webm=titulos.get("cta"))
    ficheiros.append(c)

    capitulos = capitulos_longo(ficheiros, blocos, inicio_partida, fim_falas)
    lista = pasta_l / "lista.txt"
    lista.write_text("".join(f"file '{p.name}'\n" for p in ficheiros), encoding="utf-8")
    junto = pasta_l / "junto.mp4"
    # junção de blocos já re-codificados com os mesmos parâmetros (não é um corte)
    ffmpeg(["-f", "concat", "-safe", "0", "-i", "lista.txt", "-c", "copy", str(junto)], cwd=pasta_l)

    saida = SAIDA / f"{nome}.mp4"
    musicas = sorted(p for p in MUSICA.glob("*") if p.suffix.lower() in {".mp3", ".wav", ".m4a", ".ogg"})
    if musicas:
        # música livre de direitos, baixa por baixo da voz/jogo, em loop
        ffmpeg(["-i", str(junto), "-stream_loop", "-1", "-i", str(musicas[0]), "-filter_complex",
                "[1:a]volume=0.10[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy"] + AUDIO + ["-movflags", "+faststart", str(saida)], cwd=pasta)
    else:
        ffmpeg(["-i", str(junto), "-c", "copy", "-movflags", "+faststart", str(saida)], cwd=pasta)
    if not primeiro_frame_ok(saida):
        raise RuntimeError(f"{saida.name} começa com ecrã preto")
    return {"tipo": "longo", "ficheiro": str(saida.relative_to(PASTA)), "duracao_s": round(duracao(saida), 1),
            "blocos": [{"inicio": mmss(b["inicio_s"]), "fim": mmss(b["fim_s"]), "minuto_partida":
                        max(0, int((b["pico_s"] - inicio_partida) // 60))} for b in blocos],
            "capitulos": capitulos, "musica": musicas[0].name if musicas else None,
            "avisos_gancho": [aviso_gancho] if aviso_gancho else [], "gancho": {
                "ini": round(melhor["g_ini"], 1), "fim": round(melhor["g_fim"], 1), **det_gancho}}


def capitulos_longo(ficheiros, blocos, inicio_partida, fim_falas=()):
    """Capítulos do YouTube (descrição): 1.º em 0:00, cada um com pelo menos 10 s."""
    def fase(b):
        nota = b.get("nota", "").upper()
        for multi in ("PENTA", "QUADRA", "TRIPLE", "DOUBLE"):
            if f"{multi} KILL" in nota:
                return f"O {multi.lower()} kill"
        for chave, nome in (("TEAMFIGHT", "A teamfight"), ("ACE", "O ACE"), ("BARÃO", "O Barão"),
                            ("BUILD", "A build"), ("NEXUS", "O Nexus"), ("QUEM SOU EU", "Quem sou eu"),
                            ("INSCRI", "Recado pra vocês")):
            if chave in nota:
                return nome
        minuto = (b["pico_s"] - inicio_partida) / 60
        if minuto < 0:
            return "Antes da partida"
        return "Fase de rotas" if minuto < 14 else "Meio do jogo" if minuto < 25 else "Fim de jogo"

    duracoes = [duracao(f) for f in ficheiros]
    n_resultado = len(ficheiros) - 2 - len(blocos) - len(fim_falas)  # explosão do Nexus (0 ou 1)
    nomes = (["Gancho"] + [fase(b) for b in blocos] + ["O resultado"] * n_resultado
             + [fase(b) for b in fim_falas] + ["O resultado"])  # o cartão final
    caps, t = [], 0.0
    for nome, d in zip(nomes, duracoes):
        if nome == "O resultado" and caps and caps[-1]["nome"] == "O resultado":
            pass
        elif not caps or caps[-1]["nome"] != nome:
            if caps and t - caps[-1]["t"] < 10:
                caps[-1]["nome"] = nome  # capítulo anterior curto demais: substitui
            else:
                caps.append({"t": round(t, 1), "nome": nome})
        t += d
    if len(caps) > 1 and t - caps[-1]["t"] < 10:  # o último também tem de ter 10 s (o cartão final sozinho tem 6)
        caps.pop()
    return caps


# ---------------------------------------------------------------- thumbnail

def rosto_da_cam(cam, t, pasta, centro_x=0.52):
    """Frame da webcam no instante t, recortado à volta da cara (520 px de altura); None se não achar cara."""
    png = pasta / "thumb_cam.png"
    ffmpeg(["-ss", f"{t:.2f}", "-i", str(cam), "-frames:v", "1", str(png)], cwd=pasta)
    img = cv2.imread(str(png))
    alt, larg = img.shape[:2]
    if hasattr(cv2, "CascadeClassifier"):
        caras = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml").detectMultiScale(
            cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 1.1, 6, minSize=(80, 80))
        if not len(caras):
            return None
        x, y, w, h = max(caras, key=lambda c: c[2] * c[3])
        lado = int(h * 2.2)  # cabeça + ombros
        cx, cy = x + w // 2, y + int(h * 0.65)
    else:  # este opencv não traz o detetor de caras: enquadramento fixo do Galaxy S25 (cara ao centro, 31/10)
        lado, cx, cy = int(alt * 0.85), int(larg * centro_x), int(alt * 0.5)  # 'thumb_rosto_x' no projeto
    x0 = max(0, min(img.shape[1] - lado, cx - lado // 2))
    y0 = max(0, min(img.shape[0] - lado, cy - lado // 2))
    im = Image.open(png).convert("RGB").crop((x0, y0, x0 + lado, y0 + lado)).resize((520, 520), Image.LANCZOS)
    return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.2)).enhance(1.1)


def thumbnail(video, layout, m, proj, pasta, nome, cam=None):
    gx, gy, gw, gh = layout["jogo"]
    png = pasta / "thumb_frame.png"
    ffmpeg(["-ss", f"{m['pico_s']:.2f}", "-i", str(video), "-frames:v", "1", str(png)], cwd=pasta)
    frame = Image.open(png).convert("RGB")
    jogo = frame.crop((gx, gy, gx + gw, gy + gh))
    # aproxima um pouco o centro (onde está a ação) e dá mais cor/contraste
    zx, zy = int(gw * 0.12), int(gh * 0.12)
    im = jogo.crop((zx, zy, gw - zx, gh - zy)).resize((1280, 720), Image.LANCZOS)
    im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.35)).enhance(1.15)
    rosto = rosto_da_cam(cam, proj.get("thumb_rosto_s", m["pico_s"]), pasta, proj.get("thumb_rosto_x", 0.52)) \
        if cam else None
    destino = SAIDA / f"{nome}_thumb.jpg"
    # capa nova no visual do kit, com 3 composições que se alternam (capa_kit.py); se falhar, a capa antiga abaixo
    if proj.get("kit", True) and kit_hf.disponivel():
        try:
            import capa_kit
            im.save(pasta / "capa_frame.jpg", quality=95)
            if rosto:
                rosto.save(pasta / "capa_rosto.jpg", quality=95)
            riot = json.loads((pasta / "riot.json").read_text(encoding="utf-8")) if (pasta / "riot.json").exists() else {}
            lay = capa_kit.capa(proj, riot, pasta / "capa_frame.jpg", pasta / "capa_rosto.jpg" if rosto else None,
                                destino, pasta / "kit")
            capa_kit.registar(lay)
            print(f"    capa: {lay}")
            return str(destino.relative_to(PASTA))
        except Exception as e:
            print(f"    capa do kit falhou ({str(e)[:200]}) — capa antiga")
    if rosto:  # cara grande à direita, recortada da webcam gravada à parte (a reação vende o clique)
        borda = Image.new("RGB", (rosto.width + 16, rosto.height + 16), (255, 215, 0))
        borda.paste(rosto, (8, 8))
        im.paste(borda, (1280 - borda.width, 720 - borda.height))
    elif "webcam" in layout and layout["jogo"][1] > 0:
        cx, cy, cw, ch = layout.get("rosto") or layout["webcam"]
        cam = frame.crop((cx, cy, cx + cw, cy + ch))
        # recorta o centro da webcam (a cara) em formato quadrado
        lado = min(cw, ch)
        cam = cam.crop(((cw - lado) // 2, (ch - lado) // 2, (cw + lado) // 2, (ch + lado) // 2)).resize((430, 430))
        borda = Image.new("RGB", (442, 442), (255, 215, 0))
        borda.paste(cam, (6, 6))
        im.paste(borda, (1280 - 442 - 24, 720 - 442 - 24))
    texto = proj.get("thumb") or f"{proj['campeao'].upper()}\n{proj['funcao']}"
    d = ImageDraw.Draw(im)
    tamanho = 150 if max(len(l) for l in texto.split("\n")) <= 9 else 115
    fonte = ImageFont.truetype(FONTE, tamanho)
    d.multiline_text((40, 40), texto, font=fonte, fill=(255, 230, 0), spacing=10, stroke_width=10, stroke_fill="black")
    destino = SAIDA / f"{nome}_thumb.jpg"
    im.save(destino, quality=92)
    return str(destino.relative_to(PASTA))


# ---------------------------------------------------------------- principal

def main(projeto, fazer_shorts=True, fazer_longo=True):
    pasta = TRABALHO / projeto
    info = json.loads((pasta / "momentos.json").read_text(encoding="utf-8"))
    transcricao = json.loads((pasta / "transcricao.json").read_text(encoding="utf-8"))["segmentos"]
    video = Path(info["gravacao"])
    video = video if video.is_absolute() else PASTA / video  # o ffmpeg corre dentro da pasta do projeto
    layout = LAYOUTS[info["formato"]]
    cam = video.parent / f"CAM_{re.sub(r'[^\w\-]+', '_', video.stem)}.mp4"  # Source Record do OBS
    if not cam.exists():  # o Source Record às vezes começa 1–2 s depois → nome com outro segundo
        m = re.match(r"(\d{4}-\d{2}-\d{2})[ _](\d{2})-(\d{2})-(\d{2})", video.stem)
        perto = []
        if m:
            from datetime import datetime
            t0 = datetime.strptime("".join(m.groups()), "%Y-%m-%d%H%M%S")
            for c in video.parent.glob("CAM_*.mp4"):
                mc = re.match(r"CAM_(\d{4}-\d{2}-\d{2})_(\d{2})-(\d{2})-(\d{2})$", c.stem)
                if mc and abs((datetime.strptime("".join(mc.groups()), "%Y-%m-%d%H%M%S") - t0).total_seconds()) <= 3:
                    perto.append(c)
        cam = perto[0] if perto else cam
    cam = cam if cam.exists() else None
    proj = carregar_projeto(pasta, info)
    global MOLDURA  # moldura da webcam na cor do campeão (03/11: o amarelo grosso era do visual antigo)
    MOLDURA = kit_hf.tema(proj.get("campeao", "")).get("cor", "#FFD700").replace("#", "0x")
    SAIDA.mkdir(exist_ok=True)
    edicao_f = pasta / "edicao.json"
    edicao = json.loads(edicao_f.read_text(encoding="utf-8")) if edicao_f.exists() else {"projeto": projeto, "videos": []}

    if fazer_shorts:
        edicao["videos"] = [v for v in edicao["videos"] if v["tipo"] != "short"]
        shorts = jogadas_manuais(proj, "shorts_manuais") or escolher_shorts(info["momentos"])
        for i, m in enumerate(shorts, 1):
            nome = f"{projeto}_short{i}"
            print(f"  Short {i}: momento #{m['n']} ({m['minuto']})...")
            s = render_short(video, layout, m, i, pasta, proj, transcricao, nome, cam)
            s["tiktok"] = versao_tiktok(s, nome, pasta)
            s["thumbnail_momento"] = m["n"]
            edicao["videos"].append(s)
            print(f"    {s['duracao_s']} s · TikTok {s['tiktok']['mb']} MB · legendas: {'sim' if s['legendas'] else 'não'}")
    if fazer_longo:
        edicao["videos"] = [v for v in edicao["videos"] if v["tipo"] != "longo"]
        print("  Vídeo longo...")
        nome = f"{projeto}_longo"
        lg = render_longo(video, layout, info, proj, pasta, nome, cam)
        melhor = (jogadas_manuais(proj, "shorts_manuais") or info["momentos"])[0]
        lg["thumbnail"] = thumbnail(video, layout, melhor, proj, pasta, nome, cam)
        edicao["videos"].append(lg)
        print(f"    {mmss(lg['duracao_s'])} em {len(lg['blocos'])} blocos · música: {lg['musica'] or 'nenhuma (recursos\\musica vazio)'}")
    edicao_f.write_text(json.dumps(edicao, ensure_ascii=False, indent=1), encoding="utf-8")
    return edicao


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        raise SystemExit("Uso: editar.py <projeto> [--so-shorts | --so-longo]")
    main(args[0], fazer_shorts="--so-longo" not in args, fazer_longo="--so-shorts" not in args)
