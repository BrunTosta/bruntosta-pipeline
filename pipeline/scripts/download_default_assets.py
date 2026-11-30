"""Popula o acervo padrão de assets da pipeline (10/11).

- assets/emojis/: emojis do Twemoji (72 px, CC-BY 4.0) e do Noto (512 px, Apache 2.0) — skull, clown, fire, joy,
  sunglasses. Baixa só o que faltar.
- assets/sfx/: boom.wav, error.wav, pop.wav SINTETIZADOS no FFmpeg (sem direitos de terceiros). O boom imita o
  "impacto grave" dos memes (queda de grave + estalo + cauda longa), mas é um som original — o "Vine Boom"
  verdadeiro não tem uma fonte com licença clara e pode gerar reclamação de direitos num canal monetizado.
- assets/vfx/: GIFs de reação. NÃO são baixados: GigaChad (foto de uma pessoa real, direitos do fotógrafo) e
  Nazaré Confusa (cena de novela da Globo, atriz real) são conteúdo de terceiros. O script só confere se o Bruno
  colocou os arquivos e avisa o que falta. A pipeline usa o que estiver lá (por conta e risco dele).

Uso: .venv/Scripts/python.exe scripts/download_default_assets.py [--refazer-sfx]
"""
import subprocess
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ASSETS = RAIZ / "assets"
EMOJIS = {"skull": "1f480", "clown": "1f921", "fire": "1f525", "joy": "1f602", "sunglasses": "1f60e"}
TWEMOJI = "https://cdn.jsdelivr.net/gh/twitter/twemoji@14.0.2/assets/72x72/{c}.png"
NOTO = "https://cdn.jsdelivr.net/gh/googlefonts/noto-emoji@v2.047/png/512/emoji_u{c}.png"
SFX = {
    # impacto grave: queda de 70→38 Hz + harmónico + estalo de ruído no ataque, cauda de ~1,4 s
    "boom.wav": ("aevalsrc='0.9*sin(2*PI*(38+32*exp(-9*t))*t)*exp(-2.6*t)"
                 "+0.35*sin(4*PI*(38+32*exp(-9*t))*t)*exp(-5*t)"
                 "+0.25*(random(0)*2-1)*exp(-60*t)':d=1.6:s=48000,"
                 "aecho=0.6:0.5:60|120:0.25|0.15,alimiter=limit=0.95"),
    # buzina de erro: onda quadrada grave com duas notas descendo
    "error.wav": ("aevalsrc='0.45*(2*gt(sin(2*PI*(220-60*gte(t\\,0.22))*t)\\,0)-1)*exp(-3*t)':d=0.6:s=48000,"
                  "lowpass=f=2500"),
    # pop curto ascendente
    "pop.wav": "aevalsrc='sin(2*PI*(900+4000*t)*t)*exp(-30*t)':d=0.15:s=48000",
}
GIFS = ["gigachad.gif", "nazare.gif"]


def baixar(url, destino):
    req = urllib.request.Request(url, headers={"User-Agent": "bruntosta-pipeline/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        dados = r.read()
    if not dados.startswith(b"\x89PNG"):
        raise ValueError("não é PNG")
    destino.write_bytes(dados)


def main():
    refazer = "--refazer-sfx" in sys.argv
    ok, falhou, avisos = [], [], []

    pasta = ASSETS / "emojis"
    pasta.mkdir(parents=True, exist_ok=True)
    for nome, c in EMOJIS.items():
        for url, arq in ((TWEMOJI.format(c=c), f"{nome}.png"), (NOTO.format(c=c), f"{nome}_512.png")):
            f = pasta / arq
            if f.exists():
                ok.append(f"emojis/{arq} (já existia)")
                continue
            try:
                baixar(url, f)
                ok.append(f"emojis/{arq}")
            except Exception as e:
                falhou.append(f"emojis/{arq}: {e}")

    pasta = ASSETS / "sfx"
    pasta.mkdir(parents=True, exist_ok=True)
    for nome, expr in SFX.items():
        f = pasta / nome
        if f.exists() and not (refazer and nome == "boom.wav"):
            ok.append(f"sfx/{nome} (já existia)")
            continue
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", expr, "-ac", "2", str(f)],
                           capture_output=True, text=True)
        (ok if r.returncode == 0 and f.exists() else falhou).append(
            f"sfx/{nome} (sintetizado)" if r.returncode == 0 else f"sfx/{nome}: {r.stderr.strip()[:150]}")

    # todos os SFX com pico em -1 dB: o mix da pipeline aplica -12 dB por cima (regra 11: efeitos a -10/-12 dB)
    import numpy as np
    import soundfile as sf
    for nome in SFX:
        f = pasta / nome
        if f.exists():
            y, sr = sf.read(str(f))
            pico = float(np.abs(y).max()) or 1.0
            if abs(20 * np.log10(pico) + 1) > 0.3:
                sf.write(str(f), y * (10 ** (-1 / 20) / pico), sr)

    pasta = ASSETS / "vfx"
    pasta.mkdir(parents=True, exist_ok=True)
    for g in GIFS:
        if (pasta / g).exists():
            ok.append(f"vfx/{g} (colocado pelo Bruno)")
        else:
            avisos.append(f"vfx/{g} não baixado (conteúdo de terceiros) — coloque o arquivo se quiser usar")

    print("OK:")
    for x in ok:
        print("  +", x)
    if falhou:
        print("FALHOU:")
        for x in falhou:
            print("  -", x)
    for x in avisos:
        print("  !", x)
    return 1 if falhou else 0


if __name__ == "__main__":
    sys.exit(main())
