"""Carrega o faster-whisper na placa gráfica (RTX 3060).

No Windows as bibliotecas CUDA instaladas por pip (nvidia-cublas-cu12, nvidia-cudnn-cu12)
não são encontradas sozinhas; aqui indicamos ao Python onde estão.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

_nvidia = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
for _bin in _nvidia.glob("*/bin"):
    os.add_dll_directory(str(_bin))
    os.environ["PATH"] = str(_bin) + os.pathsep + os.environ["PATH"]

from faster_whisper import WhisperModel  # noqa: E402


def carregar_modelo(tamanho="small"):
    """'small' é rápido e chega para falas curtas; 'medium' é mais preciso (mais lento)."""
    try:
        return WhisperModel(tamanho, device="cuda", compute_type="float16")
    except Exception as e:
        print(f"Aviso: Whisper sem placa gráfica ({e}); a usar o processador (mais lento).")
        return WhisperModel(tamanho, device="cpu", compute_type="int8")
