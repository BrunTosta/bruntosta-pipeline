"""Stories de chamada para o canal (08/11, pedido do Bruno: "stories no TikTok e no Instagram para acessar o meu canal").

Pega num Short já renderizado (vertical 1080x1920), corta um trecho curto e põe por cima:
  - título do kit (Cinzel, tema do campeão) fixo na junção câmara/jogo;
  - faixa de chamada no fundo (por cima do HUD): "VÍDEO NOVO NO YOUTUBE" + "@bruntosta".
O meio do jogo fica livre para o Bruno colar o adesivo de link no Instagram.

Uso (no projeto.json, campo "stories": [{"de": "saida\\..._din1.mp4", "ini": 3.0, "dur": 12, "titulo": "...", "linha": "..."}]):
  .venv\\Scripts\\python.exe scripts\\stories.py <projeto>
Saída: saida\\stories\\<projeto>_story<i>.mp4 (+ .jpg de pré-visualização).
"""
import json
import sys
from pathlib import Path

import editar as E
import kit_hf

W, H = 1080, 1920
CAM_H = 576
FONTE = "C\\:/Windows/Fonts/seguibl.ttf"


def _txt(t):
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")


def fazer(projeto, i, st, campeao, funcao):
    pasta = E.TRABALHO / projeto
    origem = Path(st["de"])
    origem = origem if origem.is_absolute() else E.PASTA / origem
    dur = float(st.get("dur", 12))
    p_tit, _ = kit_hf.titulo(pasta / "kit", f"story{i}", st["titulo"], campeao, W, H, y=CAM_H - 150, segura=True,
                             dur=dur, kicker=f"{campeao} {funcao}", fonte_max=84)
    webm = kit_hf.renderizar([p_tit])[0]
    cor = kit_hf.tema(campeao).get("cor", "#8A4DFF").replace("#", "0x")
    bruto1 = st.get("chamada", "VÍDEO NOVO NO YOUTUBE")
    tam1 = min(70, int(W * 0.9 / (0.66 * len(bruto1))))  # Segoe UI Black ≈ 0,66 em por letra em maiúsculas
    linha1 = _txt(bruto1)
    linha2 = _txt(st.get("linha", "@bruntosta"))
    f = (f"[0:v]trim=start={st['ini']}:duration={dur},setpts=PTS-STARTPTS[g];"
         f"[1:v]setpts=PTS-STARTPTS[t];[g][t]overlay=0:0:eof_action=repeat[a];"
         f"[a]drawbox=x=0:y={H - 330}:w={W}:h=330:color=0x0B0314@1.0:t=fill,"
         f"drawbox=x=0:y={H - 334}:w={W}:h=4:color={cor}@0.95:t=fill,"
         f"drawtext=fontfile='{FONTE}':text='{linha1}':fontsize={tam1}:fontcolor=white:x=(w-tw)/2:y={H - 300},"
         f"drawtext=fontfile='{FONTE}':text='{linha2}':fontsize=54:fontcolor=0xFFD84A:x=(w-tw)/2:y={H - 205},"
         f"fade=t=in:st=0:d=0.25[v];"
         f"[0:a]atrim=start={st['ini']}:duration={dur},asetpts=PTS-STARTPTS,afade=t=in:d=0.2,"
         f"afade=t=out:st={dur - 0.4}:d=0.4[am]")
    destino = E.SAIDA / "stories"
    destino.mkdir(parents=True, exist_ok=True)
    saida = destino / f"{projeto}_story{i}.mp4"
    E.ffmpeg(["-i", str(origem), "-c:v", "libvpx-vp9", "-i", str(webm), "-filter_complex", f, "-map", "[v]",
              "-map", "[am]"] + E.NVENC + E.AUDIO + ["-t", f"{dur:.3f}", "-movflags", "+faststart", str(saida)],
             cwd=pasta)
    E.ffmpeg(["-ss", "2.5", "-i", str(saida), "-frames:v", "1", "-q:v", "3", str(saida.with_suffix(".jpg"))], cwd=pasta)
    return saida


def main(projeto):
    proj = json.loads((E.TRABALHO / projeto / "projeto.json").read_text(encoding="utf-8"))
    for i, st in enumerate(proj.get("stories", []), 1):
        s = fazer(projeto, i, st, proj["campeao"], proj["funcao"])
        print(f"  story {i}: {s.name} · {E.duracao(s):.1f} s · {s.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
