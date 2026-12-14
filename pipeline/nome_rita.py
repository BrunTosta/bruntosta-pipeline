"""nome_rita.py — o "botão" da Rita é o nome dela (06/12).

Bruno (06/12): "o botão de chamar Rita seria o nome dela... assim ela não fica me ouvindo o tempo todo... se eu for
responder o chat, ela não tem que ouvir".

Roda NO PC (Whisper small, que já estava baixado em ~/.cache/huggingface): nada vai pro Google para decidir.
O coach junta cada fala sua; este módulo transcreve o começo (ou a fala inteira, se o nome vier no fim) e diz se
tem "Rita" / "Rito" / "Rita Gomes". Só então a fala inteira (com o nome) vai pra Rita.
Usa a placa de vídeo se o CUDA estiver instalado; senão CPU com 4 núcleos (~1,4 s por checagem com o small).
"""
import re
import time

import numpy as np


def _dlls_nvidia():
    """06/12: cuBLAS/cuDNN vêm dos pacotes nvidia-* do venv; no Windows as DLLs precisam estar no caminho."""
    import os
    import site
    from pathlib import Path
    for base in site.getsitepackages():
        for pasta in (Path(base) / "nvidia").glob("*/bin"):
            os.add_dll_directory(str(pasta))
            os.environ["PATH"] = str(pasta) + os.pathsep + os.environ.get("PATH", "")

NOME = re.compile(r"\b(rita|ritinha|reeta|ritta|rida|rito|ritó|riti|gomes|rita\s*gomes|rito\s*gomes)\b", re.I)
DICA = "Rita"   # hotwords: puxa para "Rita" sem inventar o nome no silêncio (initial_prompt inventava)


class PortaoNome:
    def __init__(self, modelo="small", nucleos=4, lingua="pt"):
        self.lingua = lingua            # 06/12: None = detecta a língua (Discord: amigo gringo chamando "Rita")
        try:
            _dlls_nvidia()
        except Exception:
            pass
        from faster_whisper import WhisperModel
        t = time.time()
        try:
            self.m = WhisperModel(modelo, device="cuda", compute_type="int8_float16")
            self.onde = "placa de vídeo"
            self.ouvir(np.zeros(16000, np.int16).tobytes())    # sem as DLLs do CUDA, falha aqui
        except Exception:
            self.m = WhisperModel(modelo, device="cpu", compute_type="int8", cpu_threads=nucleos)
            self.onde = "CPU"
        self.ouvir(np.zeros(16000, np.int16).tobytes())            # aquece
        self.carga_s = time.time() - t

    def ouvir(self, pcm16: bytes, sr=16000):
        """Devolve (tem_nome, texto, segundos_gastos)."""
        t = time.time()
        a = np.frombuffer(pcm16, np.int16).astype(np.float32) / 32768
        if sr != 16000:
            a = np.interp(np.linspace(0, len(a), int(len(a) * 16000 / sr), endpoint=False), np.arange(len(a)), a)
        segs, info = self.m.transcribe(a, language=self.lingua, beam_size=1, hotwords=DICA, vad_filter=False,
                                       condition_on_previous_text=False, without_timestamps=True)
        texto = " ".join(s.text for s in segs).strip()
        # 08/12 noite: na call, áudio fraco fazia o Whisper "achar" hindi/finlandês e o "Rita" virava "रेट आई आई".
        # Língua fora de pt/en/es = ouve de novo em português.
        if self.lingua is None and getattr(info, "language", "pt") not in ("pt", "en", "es"):
            segs, info = self.m.transcribe(a, language="pt", beam_size=1, hotwords=DICA, vad_filter=False,
                                           condition_on_previous_text=False, without_timestamps=True)
            texto = " ".join(s.text for s in segs).strip()
        # 08/12 (tradutora ao vivo): a língua que o Whisper achou nesta fala (só vale com lingua=None)
        self.lingua_ultima = (getattr(info, "language", None), float(getattr(info, "language_probability", 0) or 0))
        return bool(NOME.search(texto)), texto, time.time() - t
