"""TESTE A (16/11) — ficha da partida: um texto compacto que junta TUDO o que é medido de uma gravação,
para uma leitura editorial (IA ou humano) escolher momentos sem depender só de kills.
Avulso: só lê dados existentes e escreve trabalho/<projeto>/teste_a/ficha_partida.txt. Não corta, não renderiza, não altera o pipeline.

Fontes (todas reais):
  - transcrição Whisper medium (legendas_auto.json: fala + falante B/R/G/? + dB do mic)
  - Riot (riot.json): kills, mortes, assistências, estruturas, monstros  → tempo da gravação = t + OFFSET
  - mic (faixa 0:a:1): pico por janela;  webcam (CAM): movimento na zona do rosto;  jogo (sinais.npz): movimento e TAB/morte
Uso: .venv\\Scripts\\python.exe scripts\\teste_ficha_partida.py 2026-11-16_02-23-53 39.85
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
JAN = 10.0       # segundos por janela
SR = 8000


def mmss(t):
    return f"{int(t // 60):02d}:{int(t % 60):02d}"


def faixa_db(video, mapa, passo=0.5):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-map", mapa, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    y = np.frombuffer(r.stdout, "<f4")
    n = int(SR * passo)
    k = len(y) // n
    rms = np.sqrt(np.mean(y[:k * n].reshape(k, n) ** 2, axis=1))
    return 20 * np.log10(rms + 1e-9)


def mov_cam(cam, passo=0.5):
    """Movimento médio (0-255) na zona do rosto/corpo da webcam, a 2 fps, 160x90."""
    w, h = 160, 90
    r = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(cam), "-vf", f"fps={1/passo},crop=1200:838:360:120,scale={w}:{h},format=gray",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    out, ant = [], None
    while True:
        b = r.stdout.read(w * h)
        if len(b) < w * h:
            break
        f = np.frombuffer(b, np.uint8).astype(np.int16)
        out.append(0.0 if ant is None else float(np.abs(f - ant).mean()))
        ant = f
    r.wait()
    return np.array(out)


def main(projeto, offset):
    pasta = RAIZ / "trabalho" / projeto
    video = RAIZ / "entrada" / (projeto.replace("_", " ", 1) + ".mp4")
    cam = RAIZ / "entrada" / f"CAM_{projeto}.mp4"
    falas = json.loads((pasta / "legendas_auto.json").read_text(encoding="utf-8"))
    riot = json.loads((pasta / "riot.json").read_text(encoding="utf-8"))
    z = np.load(pasta / "sinais.npz")

    mic = faixa_db(video, "0:a:1")
    cm = mov_cam(cam)
    dur = len(mic) * 0.5
    jogo_mov, morto = z["movimento"], z["morto"]
    lim_mic = np.percentile(mic[mic > -80], 90) if (mic > -80).any() else -30
    lim_cam = np.percentile(cm, 90)
    lim_jogo = np.percentile(jogo_mov, 85)

    ev = []
    nome = riot["campeao"]
    for k in riot["kills"]:
        if k.get("especial"):
            ev.append((k["t"], f"MULTIKILL x{k['multikill']} do {nome}"))
        else:
            ev.append((k["t"], f"KILL {k['assassino']} → {k['vitima']}"))
    for m in riot["mortes"]:
        ev.append((m["t"], f"MORTE do {nome} (por {m['assassino']})"))
    for a in riot["assists"]:
        ev.append((a["t"], f"assistência ({a['assassino']} → {a['vitima']})"))
    for e in riot["estruturas"]:
        ev.append((e["t"], f"{'PERDEMOS' if e['perdemos'] else 'derrubamos'} {e['tipo'].replace('_BUILDING','').lower()} {e.get('rota','')}"))
    for m in riot["monstros"]:
        ev.append((m["t"], f"{'nosso' if m['nossa'] else 'DELES'}: {m['monstro'].lower()}"))
    ev = sorted((t + offset, d) for t, d in ev)

    nomes = {"B": "BRUNO", "R": "RITO/RITA(IA)", "G": "GOMES(IA)", "J": "IA(Rito ou Gomes)", "?": "IA?"}
    linhas = [f"FICHA DA PARTIDA {projeto} — {nome} {riot['rota']} {riot['kda']} {'VITÓRIA' if riot['vitoria'] else 'DERROTA'}, "
              f"jogo começa em {mmss(offset)} da gravação, dura {mmss(riot['duracao_s'])}.",
              "Tempos = tempo da GRAVAÇÃO (mm:ss). Em cada janela de 10 s: eventos da Riot, sinais medidos e TODAS as falas.",
              "Sinais: MIC_ALTO = pico do mic do Bruno no top 10% da partida; CAM_MEXE = webcam com movimento no top 10% (gesto, reação);",
              "JOGO_AGITADO = muito movimento na tela; MORTO = tela de morte (cinza). Falantes: BRUNO (humano), RITO(IA) dicas/traduções, GOMES(IA) narra.",
              "Atenção: falas vêm do áudio (Whisper), podem ter erros de transcrição; [dB] = volume do mic do Bruno.",
              "O falante é AUTOMÁTICO (volume do mic): o som das IAs vaza no mic, então uma fala marcada BRUNO pode ser de IA",
              "(pistas: IA chama o jogador de 'Veigar', narra 'o nosso Veigar', dá dicas formais; o Bruno fala gíria, pergunta, reage).", ""]
    vazio = None
    for j in range(int(dur // JAN) + 1):
        a, b = j * JAN, (j + 1) * JAN
        i0, i1 = int(a / 0.5), int(b / 0.5)
        tags = []
        if mic[i0:i1].size and mic[i0:i1].max() >= lim_mic:
            tags.append(f"MIC_ALTO {mic[i0:i1].max():.0f}dB")
        if cm[i0:i1].size and cm[i0:i1].max() >= lim_cam:
            tags.append("CAM_MEXE")
        if jogo_mov[i0:i1].size and jogo_mov[i0:i1].max() >= lim_jogo:
            tags.append("JOGO_AGITADO")
        if morto[i0:i1].size and morto[i0:i1].mean() > 0.5:
            tags.append("MORTO")
        evs = [d for t, d in ev if a <= t < b]
        fs = [f for f in falas if a <= f[0] < b]
        if not evs and not fs:
            vazio = vazio or a
            continue
        if vazio is not None:
            linhas.append(f"[{mmss(vazio)}–{mmss(a)}] (sem fala nem evento)")
            vazio = None
        cab = f"[{mmss(a)}]"
        if evs:
            cab += " EVENTOS: " + "; ".join(evs)
        if tags:
            cab += " | " + " ".join(tags)
        linhas.append(cab)
        for f in fs:
            linhas.append(f"   {mmss(f[0])} {nomes.get(f[2], f[2])}: {f[3].strip()}" + (f" [{f[4]:.0f}dB]" if f[2] == "B" else ""))
    saida = pasta / "teste_a"
    saida.mkdir(exist_ok=True)
    (saida / "ficha_partida.txt").write_text("\n".join(linhas), encoding="utf-8")
    print(f"ficha: {saida / 'ficha_partida.txt'}  ({len(linhas)} linhas)")


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]))
