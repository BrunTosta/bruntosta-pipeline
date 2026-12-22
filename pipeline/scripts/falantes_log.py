"""Quem fala o quê (17/11): casa cada fala do Whisper com o log das vozes de IA pelo RELÓGIO (wall_epoch) + texto.
Melhoria pedida pelo teste A: o volume do mic sozinho confundia, porque o som das IAs vaza no microfone.
  - log "AI" = Rita, "GOMES" = Gomes; "Bruno" = o que o reconhecimento de voz ouviu do Bruno
  - tempo na gravação = wall_epoch - início da gravação (nome do arquivo, hora de Lisboa = UTC em novembro)
Saída: trabalho/<projeto>/legendas_auto.json  [[ini, fim, "B"|"R"|"G"|"?", texto, dB_mic], ...]  (mesmo formato do teste A)
Uso: .venv\\Scripts\\python.exe scripts\\falantes_log.py 2026-11-17_01-04-28 entrada/ai_voice_log.json
"""
import difflib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
norm = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower().replace("ã", "a").replace("é", "e").replace("ê", "e").replace("á", "a")
                        .replace("í", "i").replace("ó", "o").replace("ú", "u").replace("ç", "c").replace("õ", "o").replace("â", "a"))


def main(projeto, log):
    pasta = RAIZ / "trabalho" / projeto
    video = RAIZ / "entrada" / (projeto.replace("_", " ", 1) + ".mp4")
    ini = datetime.strptime(projeto, "%Y-%m-%d_%H-%M-%S").replace(tzinfo=timezone.utc).timestamp()
    T = json.loads((pasta / "transcricao_medium.json").read_text(encoding="utf-8"))["segmentos"]
    L = [e for e in json.loads((RAIZ / log).read_text(encoding="utf-8")) if e["speaker"] in ("AI", "GOMES", "Bruno")]
    for e in L:
        e["t"] = e["wall_epoch"] - ini
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-map", "0:a:1", "-ac", "1", "-ar", "8000", "-f", "f32le", "-"],
                       capture_output=True, check=True)
    mic = np.frombuffer(r.stdout, "<f4")
    db = lambda a, b: float(20 * np.log10(np.sqrt(np.mean(mic[int(a * 8000):int(b * 8000)] ** 2)) + 1e-9)) if b > a else -200.0
    out, cont = [], {"B": 0, "R": 0, "G": 0, "?": 0}
    for s in T:
        tx = norm(s["texto"])
        melhor, quem = 0.0, None
        for e in L:
            if -25 <= s["inicio"] - e["t"] <= 25:       # o log é escrito perto da fala (antes ou depois)
                q = difflib.SequenceMatcher(None, tx, norm(e["text"])[: len(tx) + 30]).ratio()
                # fala curta dentro de uma frase longa do log
                if len(tx) > 8 and tx in norm(e["text"]):
                    q = max(q, 0.9)
                if q > melhor:
                    melhor, quem = q, e["speaker"]
        d = db(s["inicio"], s["fim"])
        if melhor >= 0.45:
            k = {"AI": "R", "GOMES": "G", "Bruno": "B"}[quem]
        else:
            k = "B" if d > -30 else "?"
        cont[k] += 1
        out.append([s["inicio"], s["fim"], k, s["texto"], round(d, 1)])
    (pasta / "legendas_auto.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(out)} falas: {cont}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
