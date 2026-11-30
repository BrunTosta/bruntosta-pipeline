"""monitor_recursos.py — mede CPU, RAM, GPU e VRAM durante a live (21/11), sem instalar nada.

Abre junto com o coach (ou sozinho) e grava a cada 20 s em trabalho/coach_lol/recursos_AAAAMMDD_HHMM.csv:
  CPU % e RAM (MB) do coach (python), do LoL (League of Legends.exe), do OBS (obs64) e do total da máquina;
  uso da placa de vídeo (%) e VRAM usada (MB) pelo nvidia-smi.
Usa só o que vem no Windows (contadores de desempenho via PowerShell) e o nvidia-smi do driver.

Uso:  .venv\\Scripts\\python.exe monitor_recursos.py            (Ctrl+C para parar)
      .venv\\Scripts\\python.exe monitor_recursos.py --resumo   (média/pico do último arquivo)
"""
import csv
import glob
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PASTA = AQUI / "trabalho" / "coach_lol"
ALVOS = {"coach": ["python"],   # o coach roda em python.exe; o monitor em pythonw.exe (fica fora da conta)
         "lol": ["League of Legends"], "obs": ["obs64"]}
PS = r"""
$p = Get-CimInstance Win32_PerfFormattedData_PerfProc_Process |
  Where-Object { $_.Name -match '^(python|pythonw|League of Legends|obs64|_Total)(#\d+)?$' } |
  Select-Object Name, PercentProcessorTime, WorkingSetPrivate
$p | ConvertTo-Json -Compress
"""
NUCLEOS = os.cpu_count() or 1


def amostra():
    linha = {"hora": datetime.now().strftime("%H:%M:%S")}
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", PS], capture_output=True, text=True,
                             timeout=20, creationflags=0x08000000).stdout
        dados = json.loads(out or "[]")
        dados = dados if isinstance(dados, list) else [dados]
    except Exception:
        dados = []
    for alvo, nomes in ALVOS.items():
        sel = [d for d in dados if d["Name"].split("#")[0] in nomes]
        linha[f"{alvo}_cpu"] = round(sum(d["PercentProcessorTime"] for d in sel) / NUCLEOS, 1)
        linha[f"{alvo}_ram_mb"] = round(sum(d["WorkingSetPrivate"] for d in sel) / 1e6)
    tot = [d for d in dados if d["Name"] == "_Total"]
    linha["total_cpu"] = round(tot[0]["PercentProcessorTime"] / NUCLEOS, 1) if tot else ""
    try:
        g = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10, creationflags=0x08000000).stdout.strip().split(",")
        linha["gpu_pct"], linha["vram_mb"] = int(g[0]), int(g[1])
    except Exception:
        linha["gpu_pct"] = linha["vram_mb"] = ""
    return linha


def gravar():
    PASTA.mkdir(parents=True, exist_ok=True)
    arq = PASTA / f"recursos_{datetime.now():%Y%m%d_%H%M}.csv"
    print(f"Gravando em {arq} (Ctrl+C para parar)")
    with arq.open("w", newline="", encoding="utf-8") as f:
        w, parado = None, 0
        while True:
            a = amostra()
            if w is None:
                w = csv.DictWriter(f, fieldnames=list(a.keys()))
                w.writeheader()
            w.writerow(a)
            f.flush()
            print(a)
            parado = parado + 1 if not a.get("coach_ram_mb") else 0
            if parado >= 6:   # coach fechado há 2 min: o monitor sai sozinho
                break
            time.sleep(20)   # cada leitura custa ~1 núcleo por 1-2 s; 20 s não pesa no jogo


def resumo(arq=None):
    arq = arq or max(glob.glob(str(PASTA / "recursos_*.csv")), key=os.path.getmtime)
    linhas = list(csv.DictReader(open(arq, encoding="utf-8")))
    print(f"{arq}: {len(linhas)} amostras")
    for k in linhas[0]:
        if k == "hora":
            continue
        v = [float(x[k]) for x in linhas if x[k] not in ("", None)]
        if v:
            print(f"  {k:<14} média {sum(v) / len(v):8.1f}   pico {max(v):8.1f}")


if __name__ == "__main__":
    if "--resumo" in sys.argv:
        resumo()
    elif "--uma" in sys.argv:
        print(amostra())
    else:
        gravar()
