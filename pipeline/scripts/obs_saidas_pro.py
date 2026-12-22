"""20/12: monta as saídas do OBS profissional (OBS FECHADO). Nunca imprime chaves.
Principal = YouTube horizontal (chave fixa). Aitum Multistream (horizontal) = Twitch, Kick, Facebook.
Vertical (Aitum Vertical) = YouTube vertical, TikTok (via Restream), Instagram (chave muda a cada live)."""
import json, shutil, time, os
from pathlib import Path
A = Path(os.environ["APPDATA"]) / "obs-studio"; C = Path(r"C:\Users\brunn\Videos\bruntosta-pipeline\config")
PROF = A / "basic/profiles/Lives"; carimbo = time.strftime("%Y%m%d_%H%M")

def le_par(nome):
    f = C / f"{nome}_stream_key.txt"
    if not f.exists(): return None
    t = [l.strip() for l in f.read_text(encoding="utf-8-sig").splitlines() if l.strip() and "COLE AQUI" not in l]
    srv = [l for l in t if l.lower().startswith(("rtmp", "srt"))]; key = [l for l in t if not l.lower().startswith(("rtmp", "srt"))]
    return (srv[0], key[0]) if srv and key else None

def bak(p): shutil.copy2(p, str(p) + f".antes_pro_{carimbo}")

# chaves fixas do YouTube direto da API (horizontal = stream 1440p60; vertical = "Vertical stream key")
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
_y = build("youtube", "v3", credentials=Credentials.from_authorized_user_file(str(C / "token.json")))
_st = _y.liveStreams().list(part="snippet,cdn", mine=True, maxResults=50).execute()["items"]
yt_v = [s for s in _st if "vertical" in s["snippet"]["title"].lower()][0]["cdn"]["ingestionInfo"]["streamName"]
yt_h = [s for s in _st if "vertical" not in s["snippet"]["title"].lower()][0]["cdn"]["ingestionInfo"]["streamName"]
restream = (C / "restream_stream_key.txt").read_text(encoding="utf-8-sig").strip()
twitch = (C / "twitch_stream_key.txt").read_text(encoding="utf-8-sig").strip()

# 1) principal
s = PROF / "service.json"; bak(s)
json.dump({"type": "rtmp_custom", "settings": {"server": "rtmps://a.rtmps.youtube.com:443/live2", "key": yt_h,
           "use_auth": False, "bwtest": False}}, open(s, "w", encoding="utf-8"))
e = PROF / "streamEncoder.json"; bak(e)
enc = json.load(open(e, encoding="utf-8")); enc.update({"rate_control": "CBR", "bitrate": 6000, "keyint_sec": 2})
json.dump(enc, open(e, "w", encoding="utf-8"))

# 2) Aitum Multistream (horizontal, mesmo encoder do principal)
am = A / "plugin_config/aitum-multistream/config.json"; bak(am)
d = json.load(open(am, encoding="utf-8"))
saidas = [{"name": "Twitch", "stream_server": "rtmp://live.twitch.tv/app", "stream_key": twitch, "advanced": False}]
for nome, rot in (("kick", "Kick"), ("facebook", "Facebook")):
    p = le_par(nome)
    if p: saidas.append({"name": rot, "stream_server": p[0], "stream_key": p[1], "advanced": False})
    else: print(f"{rot}: chave ainda não salva — fica de fora por enquanto")
for pr in d["profiles"]:
    if pr["name"] == "Lives": pr["outputs"] = saidas; pr["video_encoder_description0"] = "1920x1080 60fps 6000Kbps"
json.dump(d, open(am, "w", encoding="utf-8"))

# 3) Vertical
vc = A / "plugin_config/vertical-canvas/config.json"; bak(vc)
v = json.load(open(vc, encoding="utf-8")); c = v["canvas"][0]
c["streaming_match_main"] = False; c["stream_advanced_settings"] = True; c["streaming_video_bitrate"] = 6000
c["stream_encoder"] = "obs_nvenc_h264_tex"
c["stream_encoder_settings"] = {"rate_control": "CBR", "bitrate": 6000, "keyint_sec": 2, "preset": "p5", "profile": "high"}
outs = [{"enabled": True, "name": "YouTube Vertical", "stream_server": "rtmps://a.rtmps.youtube.com:443/live2", "stream_key": yt_v, "advanced": False},
        {"enabled": True, "name": "TikTok (Restream)", "stream_server": "rtmp://live.restream.io/live", "stream_key": restream, "advanced": False}]
ig = le_par("instagram")
if ig: outs.append({"enabled": True, "name": "Instagram", "stream_server": ig[0], "stream_key": ig[1], "advanced": False})
c["stream_outputs"] = outs
json.dump(v, open(vc, "w", encoding="utf-8"), ensure_ascii=False)
print("Principal: YouTube horizontal | Multistream:", ", ".join(x["name"] for x in saidas), "| Vertical:", ", ".join(x["name"] for x in outs))
