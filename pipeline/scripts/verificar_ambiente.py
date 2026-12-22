"""Verifica se todas as ferramentas do pipeline estão instaladas e a funcionar."""
import importlib
import shutil
import subprocess

MODULOS = ["scenedetect", "cv2", "faster_whisper", "ctranslate2", "librosa", "numpy",
           "googleapiclient", "google_auth_oauthlib", "google_auth_httplib2", "PIL"]

for nome in MODULOS:
    try:
        mod = importlib.import_module(nome)
        print(f"OK    {nome:22} {getattr(mod, '__version__', '')}")
    except Exception as e:
        print(f"FALTA {nome:22} {e}")

try:
    import ctranslate2
    print("GPUs CUDA visíveis para o Whisper:", ctranslate2.get_cuda_device_count())
except Exception as e:
    print("ctranslate2 sem CUDA:", e)

ffmpeg = shutil.which("ffmpeg")
print("ffmpeg:", ffmpeg)
if ffmpeg:
    enc = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    print("h264_nvenc disponível:", "h264_nvenc" in enc)
