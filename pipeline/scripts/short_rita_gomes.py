"""short_rita_gomes.py — Short vertical com a Rita e o Gomes falando por cima de jogadas reais (16/11).

Uso: .venv\\Scripts\\python.exe scripts\\short_rita_gomes.py <config.json>
config.json:
{
  "vozes": "trabalho/short_rita_gomes_novidade/vozes",      # saída de vozes_rita_gomes.py (falas.json + t_NN_quem.wav)
  "gravacao": "entrada/2026-11-16 02-23-53.mp4",
  "faixa_jogo": 2,                                          # 0:a:2 = só o som do jogo
  "kills": [677.8, 764.0, 850.3, 931.1, 1074.7],            # segundos NA GRAVAÇÃO (Riot + início do jogo)
  "multikill_final": "DOUBLE KILL",                         # card no último clipe (ou null)
  "titulo": "NOVIDADE NO CANAL", "subtitulo": "conheça a Rita e o Gomes",
  "musica": "assets/music/acao_Drop__Anno_Domini_Beats.mp3",
  "saida": "saida/short_rita_gomes_novidade.mp4"
}
Layout 1080x1920: título no topo, crachás RITA / GOMES (acende quem fala), jogo no meio (recorte central sem HUD e
sem webcam), legenda grande embaixo; flash + "+1 KILL" em cada kill e card de multikill no fim. Áudio: vozes na
frente, jogo baixo, música bem baixa, -14 LUFS.
"""
import json, subprocess, sys, textwrap, wave
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
FONTE = "C\\:/Windows/Fonts/impact.ttf"
FONTE2 = "C\\:/Windows/Fonts/seguibl.ttf"
COR = {"rita": "0xff4fa3", "gomes": "0xff9a2e"}
GAP = 0.18


def dur_wav(p):
    with wave.open(str(p)) as w:
        return w.getnframes() / w.getframerate()


def main(cfg_path):
    cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
    pasta = AQUI / cfg["vozes"]
    falas = json.loads((pasta / "falas.json").read_text(encoding="utf-8"))
    tmp = pasta.parent / "render"
    tmp.mkdir(parents=True, exist_ok=True)

    # 1) linha do tempo das falas
    t, linhas = 0.35, []
    for i, f in enumerate(falas):
        arq = pasta / f"t_{f['arquivo']}"
        d = dur_wav(arq)
        linhas.append({**f, "ini": t, "fim": t + d, "wav": arq})
        t += d + GAP
    total = round(t + 0.7, 2)

    # 2) clipes de fundo: um por kill, divididos igualmente, a kill caindo ~75% do clipe
    kills = cfg["kills"]
    n = len(kills)
    seg = total / n
    clipes = []
    for i, k in enumerate(kills):
        ini = k - seg * 0.75
        clipes.append({"ini": ini, "dur": seg, "kill_rel": i * seg + seg * 0.75})

    # 3) entradas do ffmpeg
    g = str(AQUI / cfg["gravacao"])
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for c in clipes:
        cmd += ["-ss", f"{c['ini']:.3f}", "-t", f"{c['dur']:.3f}", "-i", g]
    for l in linhas:
        cmd += ["-i", str(l["wav"])]
    mus_i = len(clipes) + len(linhas)
    cmd += ["-stream_loop", "-1", "-i", str(AQUI / cfg["musica"])]
    pop_i, boom_i = mus_i + 1, mus_i + 2
    cmd += ["-i", str(AQUI / "assets/sfx/pop.wav"), "-i", str(AQUI / "assets/sfx/boom.wav")]

    fx = []
    # vídeo de cada clipe: fundo desfocado + jogo recortado no centro (sem HUD de baixo e sem webcam)
    for i in range(n):
        fx.append(f"[{i}:v]fps=60,split[a{i}][b{i}];"
                  f"[a{i}]scale=-2:1920,crop=1080:1920,boxblur=24:2,eq=brightness=-0.18:saturation=1.2[bg{i}];"
                  f"[b{i}]crop=1216:860:352:0,scale=1080:764,setsar=1[fg{i}];"
                  f"[bg{i}][fg{i}]overlay=0:540[v{i}];"
                  f"[{i}:a:{cfg.get('faixa_jogo', 2)}]aresample=48000,asetpts=PTS-STARTPTS[ga{i}]")
    fx.append("".join(f"[v{i}][ga{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vc][jogo]")

    # textos (cada legenda num arquivo, para não brigar com aspas/acentos)
    txt = []
    def arq_texto(nome, conteudo):
        p = tmp / nome
        p.write_text(conteudo, encoding="utf-8", newline="\n")   # \r\n do Windows dobrava o espaço entre as linhas
        return str(p).replace("\\", "/").replace(":", "\\:")

    titulo = arq_texto("titulo.txt", cfg["titulo"])
    sub = arq_texto("sub.txt", cfg.get("subtitulo", ""))
    txt.append(f"drawbox=x=0:y=0:w=iw:h=260:color=black@0.55:t=fill")
    txt.append(f"drawtext=fontfile='{FONTE}':textfile='{titulo}':fontsize='104*min(1\\,0.6+t*2)':fontcolor=0xffd23c:"
               f"borderw=7:bordercolor=black:x=(w-tw)/2:y=70")
    txt.append(f"drawtext=fontfile='{FONTE2}':textfile='{sub}':fontsize=44:fontcolor=white:borderw=4:bordercolor=black:"
               f"x=(w-tw)/2:y=190:alpha='min(1\\,max(0\\,(t-0.4)*3))'")
    # crachás: apagados sempre, acesos (com pulso) quando a pessoa fala
    pos = {"rita": (120, 300), "gomes": (580, 300)}
    for quem, (x, y) in pos.items():
        nome = arq_texto(f"nome_{quem}.txt", quem.upper())
        txt.append(f"drawbox=x={x}:y={y}:w=380:h=120:color=black@0.6:t=fill")
        fala_q = "+".join(f"between(t\\,{l['ini']:.2f}\\,{l['fim']:.2f})" for l in linhas if l["quem"] == quem) or "0"
        txt.append(f"drawbox=x={x}:y={y}:w=380:h=120:color={COR[quem]}@0.92:t=fill:enable='{fala_q}'")
        txt.append(f"drawbox=x={x}:y={y}:w=380:h=120:color=white@0.9:t=5:enable='{fala_q}'")
        txt.append(f"drawtext=fontfile='{FONTE}':textfile='{nome}':fontsize='if({fala_q}\\,76+5*sin(t*14)\\,64)':"
                   f"fontcolor='white':alpha='if({fala_q}\\,1\\,0.45)':x={x}+(380-tw)/2:y={y}+(120-th)/2")
    # legenda grande, com "pop" na entrada
    for i, l in enumerate(linhas):
        corpo = "\n".join(textwrap.wrap(l["texto"].replace("...", "…").upper(), 24))
        p = arq_texto(f"leg_{i}.txt", corpo)
        s, e = l["ini"], l["fim"] + GAP * 0.8
        txt.append(f"drawtext=fontfile='{FONTE}':textfile='{p}':fontsize='70+20*max(0\\,1-(t-{s:.2f})*6)':"
                   f"fontcolor=white:borderw=8:bordercolor=black:line_spacing=8:x=(w-tw)/2:y=1395:"
                   f"enable='between(t\\,{s:.2f}\\,{e:.2f})'")
        txt.append(f"drawbox=x=(iw-500)/2:y=1360:w=500:h=10:color={COR[l['quem']]}@0.95:t=fill:"
                   f"enable='between(t\\,{s:.2f}\\,{e:.2f})'")
    # kills: flash + "+1 KILL" (e card de multikill no fim)
    um_kill = arq_texto("kill.txt", "+1 KILL")
    multi = arq_texto("multi.txt", cfg.get("multikill_final") or "")
    for i, c in enumerate(clipes):
        k = c["kill_rel"]
        txt.append(f"drawbox=x=0:y=540:w=iw:h=764:color=white@0.45:t=fill:enable='between(t\\,{k:.2f}\\,{k + 0.10:.2f})'")
        if i == n - 1 and cfg.get("multikill_final"):
            txt.append(f"drawtext=fontfile='{FONTE}':textfile='{multi}':fontsize='130+60*max(0\\,1-(t-{k:.2f})*5)':"
                       f"fontcolor=0xffd23c:borderw=10:bordercolor=black:x=(w-tw)/2:y=600:"
                       f"enable='between(t\\,{k:.2f}\\,{k + 1.6:.2f})'")
        else:
            txt.append(f"drawtext=fontfile='{FONTE}':textfile='{um_kill}':fontsize='90+40*max(0\\,1-(t-{k:.2f})*6)':"
                       f"fontcolor=0xff5a5a:borderw=8:bordercolor=black:x=(w-tw)/2:y=600:"
                       f"enable='between(t\\,{k:.2f}\\,{k + 0.8:.2f})'")
    fx.append("[vc]" + ",".join(txt) + f",fade=t=out:st={total - 0.35:.2f}:d=0.35[vout]")

    # áudio: vozes (com atraso) + jogo baixo + música baixa + pops na troca de quem fala + boom no multikill
    vozes = []
    for j, l in enumerate(linhas):
        idx = n + j
        ms = int(l["ini"] * 1000)
        fx.append(f"[{idx}:a]aresample=48000,adelay={ms}|{ms},apad=whole_dur={total}[vz{j}]")
        vozes.append(f"[vz{j}]")
    fx.append("".join(vozes) + f"amix=inputs={len(vozes)}:normalize=0,acompressor=threshold=-18dB:ratio=3[voz]")
    fx.append(f"[jogo]volume=0.16[jg]")
    fx.append(f"[{mus_i}:a]aresample=48000,atrim=0:{total},volume=0.045,afade=t=in:d=0.6,"
              f"afade=t=out:st={total - 1.2:.2f}:d=1.2[mu]")
    trocas = [l["ini"] for j, l in enumerate(linhas) if j == 0 or linhas[j - 1]["quem"] != l["quem"]]
    pops = []
    for j, s in enumerate(trocas):
        ms = int(max(0, s - 0.05) * 1000)
        fx.append(f"[{pop_i}:a]aresample=48000,volume=0.22,adelay={ms}|{ms}[pp{j}]")
        pops.append(f"[pp{j}]")
    kfin = int(clipes[-1]["kill_rel"] * 1000)
    fx.append(f"[{boom_i}:a]aresample=48000,volume=0.35,adelay={kfin}|{kfin}[bm]")
    fx.append(f"[voz][jg][mu]{''.join(pops)}[bm]amix=inputs={3 + len(pops) + 1}:normalize=0:duration=first,"
              f"atrim=0:{total},loudnorm=I=-14:TP=-1.5:LRA=11[aout]")

    saida = AQUI / cfg["saida"]
    saida.parent.mkdir(parents=True, exist_ok=True)
    cmd += ["-filter_complex", ";".join(fx), "-map", "[vout]", "-map", "[aout]", "-t", f"{total}",
            "-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "21", "-b:v", "0", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(saida)]
    (tmp / "comando.txt").write_text(" ".join(f'"{c}"' if " " in c else c for c in cmd), encoding="utf-8")
    subprocess.run(cmd, check=True)
    print(f"ok: {saida} ({total:.1f}s)")
    (tmp / "linha_do_tempo.json").write_text(json.dumps(
        {"total": total, "falas": [{k: (str(v) if k == "wav" else v) for k, v in l.items()} for l in linhas],
         "clipes": clipes}, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
