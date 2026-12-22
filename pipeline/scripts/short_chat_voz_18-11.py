"""Short "chat de voz no LoL" (live 18/11, partida 4, ~3:14:46–3:16:53). Pedido do Bruno em 19/11: "Short do chat de voz".
Estilo Rift Pop v2 (aprovado 17/11), reaproveitando scripts/short_rift_pop_v2.py sem alterá-lo.
Arco (falas reais, sem nada inventado):
  Rita  "Agora tenta não morrer de bobeira pra aproveitar esse dano."
  Bruno "O chat de voz está on, gente. Caramba, tem um chat de voz no LoL agora. Nossa, vai dar muito mais conteúdo."
  Bruno "Olha isso aqui, isso aqui é legal, hein, chat de voz."
  (~80 s depois) Bruno "Vamos perder o jogo porque cês é ruim, bicho, são incarregáveis, por isso que vocês vão perder."
  Rita  "Responde assim: 'Uncarriable? Check the score.' Soletra U-N-C-A-R-R-I-A-B-L-E."
A webcam do OBS cobre o painel do chat de voz (ao lado do minimapa): como prova visual entra um recorte ampliado do canto
com os retratos do time (bolinhas verdes de voz) + ícone de microfone, enquanto o Bruno fala do chat de voz.
Não publica. Uso: .venv\\Scripts\\python.exe -X utf8 scripts\\short_chat_voz_18-11.py
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import short_rift_pop as rp  # noqa: E402
import short_rift_pop_v2 as v2  # noqa: E402
from whisper_gpu import carregar_modelo  # noqa: E402

PROJ_LIVE = "2026-11-18_21-22-16"
rp.REC = RAIZ / "entrada" / "2026-11-18 21-22-16.mp4"
rp.CAMV = RAIZ / "entrada" / "CAM_2026-11-18_21-22-16.mp4"
rp.PROJ = "chat_voz_18-11"                      # pasta com a transcrição revisada só deste trecho
W_ = RAIZ / "trabalho" / rp.PROJ
v2.OUT = RAIZ / "saida" / "live_2026-11-18"
v2.TMP = rp.TMP = RAIZ / "trabalho" / "rift_pop_chat_voz_18-11"

SEGS = [(11686.4, 11698.0), (11704.5, 11709.3), (11789.2, 11798.3), (11803.8, 11813.3)]
# quem fala (por intervalo da gravação); o resto é anúncio do jogo e fica fora das legendas
FALANTES = [(11686.4, 11689.6, "R"), (11689.6, 11709.5, "B"), (11789.0, 11795.6, "B"), (11795.6, 11814.0, "R")]
v2.SHORTS["chat_voz"] = {
    "segs": SEGS,
    "gancho": "TEM CHAT DE VOZ\nNO LOL AGORA?!",
    "saltos": {2: "1 MINUTO DEPOIS…"},
    "chaves": ["voz", "incarregáveis", "score"],
    "reacoes": [(11689.6, 11698.0)],
    "memes": [(11695.9, "fire", 2.0), (11792.0, "clown", 2.4), (11804.2, "skull", 3.2)],
    "impactos": [],
}
rp.CAM_ROSTO = (850, 300, 720, 720)            # nesta live o Bruno senta mais à direita (o sofá continua fora, x > 1720)
rp.CENTRO_GRANDE = (540, 1180, 1.5)             # webcam grande mais baixa: o topo fica livre para a prova do chat de voz
_tab = rp.intervalos_tab
rp.intervalos_tab = lambda a, b, vitoria=None: [] if b <= 11710.0 else _tab(a, b, vitoria)   # tela cinza da morte ≠ TAB
rp.CORRIGE.update({"cat": "chat", "encarregáveis": "incarregáveis"})
PROVA = (1640, 770, 280, 310)                   # x, y, w, h na gravação: retratos do time + minimapa + ícones de voz
PROVA_JAN = (11689.6, 11698.0)                  # enquanto ele fala do chat de voz


def transcricao_revisada():
    """Whisper medium só nos 4 trechos, trilha do mix (0:a:0) — a passada das 4 h perdeu a resposta final da Rita."""
    m = carregar_modelo("medium")
    segs = []
    for a, b in SEGS:
        y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.2f}", "-t", f"{b - a:.2f}", "-i", str(rp.REC),
                                          "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                         capture_output=True, check=True).stdout, "<f4")
        out, _ = m.transcribe(y, language="pt", vad_filter=False, word_timestamps=True, condition_on_previous_text=False)
        for s in out:
            grupo, q0 = [], None
            for w in (s.words or []):
                t = (round(a + w.start, 2), round(a + w.end, 2), w.word)
                q = next((q for x0, x1, q in FALANTES if x0 <= (t[0] + t[1]) / 2 <= x1), "?")
                if grupo and q != q0:
                    segs.append((q0, grupo))
                    grupo = []
                grupo.append(t)
                q0 = q
            if grupo:
                segs.append((q0, grupo))
    lab = [[g[0][0], g[-1][1], q, "".join(w[2] for w in g).strip(), 0] for q, g in segs]
    segs = [{"inicio": g[0][0], "fim": g[-1][1], "texto": "".join(w[2] for w in g).strip(), "palavras": g} for q, g in segs]
    segs = [s for s, l in zip(segs, lab) if l[2] != "?"]
    lab = [l for l in lab if l[2] != "?"]
    W_.mkdir(parents=True, exist_ok=True)
    (W_ / "transcricao_medium.json").write_text(json.dumps({"segmentos": segs}, ensure_ascii=False, indent=0), encoding="utf-8")
    (W_ / "legendas_auto.json").write_text(json.dumps(lab, ensure_ascii=False, indent=0), encoding="utf-8")
    for l in lab:
        print(f"  {l[0]:.1f} {l[2]} {l[3]}")


def prova(dest):
    """Recorte do canto (retratos com bolinha verde de voz + microfone) ampliado no topo, com moldura e rótulo."""
    ini = v2.OUT / "short_chat_voz.mp4"
    out_a = sum(b - a for a, b in SEGS[:0]) + (PROVA_JAN[0] - SEGS[0][0])
    out_b = PROVA_JAN[1] - SEGS[0][0]
    x, y, w, h = PROVA
    esc = 1.75
    W2, H2 = int(w * esc) // 2 * 2, int(h * esc) // 2 * 2
    fonte = (RAIZ / "assets" / "fonts" / "Anton-Regular.ttf").as_posix().replace(":", "\\:")
    fc = (f"[1:v]crop={w}:{h}:{x}:{y},scale={W2}:{H2},pad={W2 + 16}:{H2 + 16}:8:8:color=0x3DD2FF[p];"
          f"[0:v][p]overlay=x=(W-w)/2:y=150:enable='between(t,{out_a:.2f},{out_b:.2f})',"
          f"drawtext=fontfile='{fonte}':text='CHAT DE VOZ ON':fontsize=72:fontcolor=0xFFD23D:borderw=6:bordercolor=black:"
          f"x=(w-text_w)/2:y=720:enable='between(t,{out_a:.2f},{out_b:.2f})'[v]")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(ini),
                    "-ss", f"{SEGS[0][0]:.3f}", "-t", f"{SEGS[0][1] - SEGS[0][0]:.3f}", "-i", str(rp.REC),
                    "-filter_complex", fc, "-map", "[v]", "-map", "0:a", "-c:v", "h264_nvenc", "-preset", "p6", "-cq", "19",
                    "-c:a", "copy", "-movflags", "+faststart", str(dest)], check=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(dest), "-vf", "scale=720:1280", "-c:v", "libx264",
                    "-crf", "24", "-preset", "medium", "-c:a", "aac", "-b:a", "128k",
                    str(v2.OUT / "celular_short_chat_de_voz.mp4")], check=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    transcricao_revisada()
    v2.produzir("chat_voz")
    prova(v2.OUT / "short_chat_de_voz.mp4")
    print("pronto:", v2.OUT / "short_chat_de_voz.mp4")
