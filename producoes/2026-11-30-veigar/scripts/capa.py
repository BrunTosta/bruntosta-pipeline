"""Capa PROVISÓRIA do longo (30/11). O estilo aprovado (pintura semi-realista do Codex, 26/11) depende do Codex, que ainda
não foi reinstalado depois da formatação. Esta é uma composição com material real: quadro da luta do double kill (853,2 s)
+ rosto real do Bruno (assets/rosto, sem recorte de silhueta, só borda esfumada) + 1 palavra amarela com contorno.
Uso: .venv\\Scripts\\python.exe -X utf8 trabalho\\producao_2026-11-30\\capa.py [PALAVRA]"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
REC = RAIZ / "entrada" / "2026-11-30 01-49-46.mp4"
OUT = RAIZ / "saida" / "producao_2026-11-30"
PALAVRA = sys.argv[1] if len(sys.argv) > 1 else "RENDERAM"
W, H = 1280, 720

quadro = AQUI / "_capa_quadro.png"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "853.2", "-i", str(REC), "-frames:v", "1", str(quadro)], check=True)
bg = Image.open(quadro).convert("RGB").crop((240, 120, 240 + 1440, 120 + 810)).resize((W, H), Image.LANCZOS)
bg = ImageEnhance.Color(bg).enhance(1.25)
bg = ImageEnhance.Contrast(bg).enhance(1.1)
# escurece o lado do rosto e a base (legibilidade da palavra)
grad = np.zeros((H, W), np.float32)
xx = np.linspace(0, 1, W)[None, :]
yy = np.linspace(0, 1, H)[:, None]
grad = np.clip((xx - 0.45) * 1.4, 0, 0.75) + np.clip((yy - 0.6) * 1.6, 0, 0.6)
arr = np.asarray(bg).astype(np.float32) * (1 - np.clip(grad, 0, 0.85))[..., None]
bg = Image.fromarray(arr.astype(np.uint8))

rosto = Image.open(RAIZ / "assets" / "rosto" / "ref_frente_2.jpg").convert("RGB")
rosto = ImageEnhance.Contrast(rosto).enhance(1.12)
rosto = ImageEnhance.Sharpness(rosto).enhance(1.4)
lado = 640
rosto = rosto.resize((lado, lado), Image.LANCZOS)
m = Image.new("L", (lado, lado), 0)
ImageDraw.Draw(m).ellipse((60, 20, lado - 60, lado + 120), fill=255)
m = m.filter(ImageFilter.GaussianBlur(38))
bg.paste(rosto, (W - lado + 40, H - lado + 40), m)

d = ImageDraw.Draw(bg)
fonte = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", 150)
try:
    fonte.set_variation_by_name("Bold Condensed")
except Exception:
    pass
x, y = 46, H - 210
d.text((x + 6, y + 8), PALAVRA, font=fonte, fill=(0, 0, 0))
d.text((x, y), PALAVRA, font=fonte, fill=(255, 209, 102), stroke_width=9, stroke_fill=(20, 12, 30))
OUT.mkdir(parents=True, exist_ok=True)
dest = OUT / "capa_longo_PROVISORIA.jpg"
bg.save(dest, quality=93)
print(dest)
