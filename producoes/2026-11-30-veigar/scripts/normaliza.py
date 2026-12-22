"""Normalização em 2 passadas (30/11): o loudnorm de 1 passada ficava em -15,5/-15,9 LUFS nestes mixes (picos de kill/ult
travam o limitador antes de chegar no alvo). Aqui: mede o LUFS integrado do mix (ebur128), aplica o ganho exato até -14 e um
limitador de pico (~ -2 dBFS) para o true peak ficar abaixo de -1 dBTP (checagem_tecnica: -14 ± 1 LUFS, TP <= -1)."""
import re
import subprocess


def lufs(arq):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(arq), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)[-1])


def filtro(wav, alvo=-14.0):
    g = alvo - lufs(wav) + 0.4          # o limitador come um pouco do integrado
    return f"volume={g:.2f}dB,alimiter=limit=0.79:attack=1.5:release=60:level=false,aresample=48000"
