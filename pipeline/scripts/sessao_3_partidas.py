"""Junta as três edições longas da sessão em um único vídeo, sem recomprimir.

Cada partida já leva gancho, contexto, áudio do jogo, trilha baixa, legendas, cards de item e um meme pontual.
O arquivo de capítulos é escrito ao lado para a descrição do YouTube.
"""
import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "saida"
TRABALHO = RAIZ / "trabalho"


def duracao(path):
    return float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", str(path)
    ], text=True).strip())


def ts(t):
    t = int(round(t))
    return f"{t // 60}:{t % 60:02d}"


def main(projeto):
    arquivos = [SAIDA / f"{projeto}_longo_j{i}.mp4" for i in (1, 2, 3)]
    faltam = [p.name for p in arquivos if not p.exists()]
    if faltam:
        raise SystemExit("Faltam: " + ", ".join(faltam))
    pasta = TRABALHO / projeto / "sessao_3_partidas"
    pasta.mkdir(parents=True, exist_ok=True)
    lista = pasta / "lista.txt"
    lista.write_text("".join(f"file '{p.as_posix()}'\n" for p in arquivos), encoding="utf-8")
    destino = SAIDA / f"{projeto}_3_partidas_edicao_completa.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "warning", "-y", "-f", "concat", "-safe", "0",
                    "-i", str(lista), "-c", "copy", "-movflags", "+faststart", str(destino)], check=True)
    titulos = ["Partida 1 — 13/10/14 e 74K de dano", "Partida 2 — a vitória improvável",
               "Partida 3 — a última luta da sessão"]
    t, caps = 0.0, []
    for p, titulo in zip(arquivos, titulos):
        caps.append({"t": round(t, 1), "texto": f"{ts(t)} {titulo}"})
        t += duracao(p)
    resumo = {"ficheiro": str(destino.relative_to(RAIZ)), "duracao_s": round(duracao(destino), 1),
              "partidas": [str(p.relative_to(RAIZ)) for p in arquivos], "capitulos": caps}
    (pasta / "resultado.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8")
    (pasta / "capitulos.txt").write_text("\n".join(x["texto"] for x in caps) + "\n", encoding="utf-8")
    print(json.dumps(resumo, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
