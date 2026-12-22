"""20/12: YouTube horizontal reclamava "taxa de bits baixa" (ia a 6000 kbps, 1080p60; o YouTube pede ~12000).
O encoder principal era dividido com Twitch/Kick/Facebook, que não aceitam 12000. A RTX 3060 tem 1 NVENC só,
então em vez de 3 encoders novos (um por rede) cria UM:
  principal (6000)  -> Twitch   (+ Kick e Facebook no Aitum, mesmo encoder, 6000)
  Aitum "YouTube"   -> encoder próprio 12000 CBR, 1080p60
Rodar com o OBS FECHADO, pelo terminal do Windows. Faz backup de tudo. Nunca imprime chave.
Voltar atrás: --desfazer (restaura os .antes_yt12_* mais recentes)."""
import json, os, shutil, subprocess, sys, time
from pathlib import Path

A = Path(os.environ["APPDATA"]) / "obs-studio"; C = Path(r"C:\Users\brunn\Videos\bruntosta-pipeline\config")
PROF = A / "basic/profiles/Lives"; AM = A / "plugin_config/aitum-multistream/config.json"
ARQS = [PROF / "service.json", PROF / "streamEncoder.json", AM]
YT = "rtmps://a.rtmps.youtube.com:443/live2"

if subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Process obs64 -ErrorAction SilentlyContinue | Select -First 1"],
                  capture_output=True, text=True, timeout=60).stdout.strip():   # tasklist trava neste PC
    sys.exit("O OBS está aberto. Feche o OBS e rode de novo (senão ele sobrescreve a mudança ao fechar).")

if "--desfazer" in sys.argv:
    for f in ARQS:
        b = sorted(f.parent.glob(f.name + ".antes_yt12_*"))
        if b: shutil.copy2(b[-1], f); print("restaurado:", f.name)
    sys.exit()

carimbo = time.strftime("%Y%m%d_%H%M")
for f in ARQS: shutil.copy2(f, str(f) + f".antes_yt12_{carimbo}")

svc = json.load(open(ARQS[0], encoding="utf-8"))
yt_key = svc["settings"]["key"]
if "youtube" not in svc["settings"].get("server", ""):
    sys.exit("O principal já não é o YouTube (já aplicado?). Nada mudado.")
twitch = (C / "twitch_stream_key.txt").read_text(encoding="utf-8-sig").strip()

# 1) principal -> Twitch, 6000 (Twitch não passa disso)
json.dump({"type": "rtmp_custom", "settings": {"server": "rtmp://live.twitch.tv/app", "key": twitch,
           "use_auth": False, "bwtest": False}}, open(ARQS[0], "w", encoding="utf-8"))
enc = json.load(open(ARQS[1], encoding="utf-8")); enc.update({"rate_control": "CBR", "bitrate": 6000, "keyint_sec": 2})
json.dump(enc, open(ARQS[1], "w", encoding="utf-8"))

# 2) Aitum: tira a Twitch (agora é o principal) e põe o YouTube com encoder próprio
d = json.load(open(AM, encoding="utf-8"))
for pr in d["profiles"]:
    if pr["name"] != "Lives": continue
    outs = [o for o in pr["outputs"] if o.get("name") not in ("Twitch", "YouTube")]
    outs.insert(0, {"name": "YouTube", "stream_server": YT, "stream_key": yt_key, "advanced": True,
                    "video_encoder": "obs_nvenc_h264_tex", "video_encoder_index": 0,
                    "video_encoder_settings": {"rate_control": "CBR", "bitrate": 12000, "keyint_sec": 2,
                                               "preset": "p5", "profile": "high"},
                    "audio_encoder": "ffmpeg_aac", "audio_encoder_index": 0, "audio_track": 0,
                    "audio_encoder_settings": {"bitrate": 160}})
    pr["outputs"] = outs
    print("Principal: Twitch 6000 | Aitum:", ", ".join(o["name"] + (" 12000 próprio" if o.get("advanced") else " 6000") for o in outs))
json.dump(d, open(AM, "w", encoding="utf-8"))
print("Pronto. Abra o OBS e faça um teste curto: o relatório (relatorio_saidas_live.py) tem que mostrar o YouTube no ar.")
