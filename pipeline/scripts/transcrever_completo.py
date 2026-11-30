"""Whisper medium na gravação INTEIRA (trilha 0:a:0 = mix com Bruno + Rita + Gomes), palavras com tempo.
Uso: .venv\Scripts\python.exe -X utf8 scripts\transcrever_completo.py <projeto>   → trabalho/<projeto>/transcricao_medium.json"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
from whisper_gpu import carregar_modelo
p = sys.argv[1]
REC = RAIZ / "entrada" / (p.replace("_", " ", 1) + ".mp4")
OUT = RAIZ / "trabalho" / p / "transcricao_medium.json"
y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(REC), "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                 capture_output=True, check=True).stdout, dtype="<f4")
m = carregar_modelo("medium")
segs, _ = m.transcribe(y, language="pt", vad_filter=False, word_timestamps=True, condition_on_previous_text=False)
res = [{"inicio": round(s.start, 2), "fim": round(s.end, 2), "texto": s.text.strip(),
        "palavras": [(round(w.start, 2), round(w.end, 2), w.word) for w in (s.words or [])]} for s in segs]
OUT.write_text(json.dumps({"segmentos": res}, ensure_ascii=False, indent=0), encoding="utf-8")
print(p, len(res), "segmentos")
