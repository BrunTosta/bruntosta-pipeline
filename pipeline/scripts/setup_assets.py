"""Baixa a biblioteca inicial de edição para ./assets (emojis Twemoji, ícones do Veigar, SFX sintetizados).
Não baixa o ping de interrogação do LoL (arte da Riot): usar um ícone próprio.
Uso: .venv/Scripts/python.exe scripts/setup_assets.py
"""
import json, subprocess, urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ASSETS = RAIZ / "assets"
TWEMOJI = "https://cdn.jsdelivr.net/gh/twitter/twemoji@14.0.2/assets/72x72/{code}.png"
DDRAGON = "https://ddragon.leagueoflegends.com"
CDRAGON = "https://raw.communitydragon.org/latest/plugins/rcp-be-lol-game-data/global/default"
VEIGAR_ID = 45
EMOJIS = {"skull": "1f480", "clown": "1f921", "fire": "1f525", "joy": "1f602", "sunglasses": "1f60e"}
ESPECIAIS_VEIGAR = ["Q", "W", "E", "R"]  # ordem das skills no JSON do campeão


def baixar(url, destino):
    req = urllib.request.Request(url, headers={"User-Agent": "bruntosta-pipeline/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        destino.write_bytes(r.read())
    return destino


def json_de(url):
    req = urllib.request.Request(url, headers={"User-Agent": "bruntosta-pipeline/1.0"})   # 18/12: CommunityDragon recusa sem
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def emojis(relatorio):
    pasta = ASSETS / "emojis"
    pasta.mkdir(parents=True, exist_ok=True)
    for nome, code in EMOJIS.items():
        try:
            baixar(TWEMOJI.format(code=code), pasta / f"{nome}.png")
            relatorio["ok"].append(f"emojis/{nome}.png")
        except Exception as e:
            relatorio["falhou"].append(f"emojis/{nome}.png ({e})")


def lol(relatorio):
    pasta = ASSETS / "lol"
    pasta.mkdir(parents=True, exist_ok=True)
    try:
        versao = json_de(f"{DDRAGON}/api/versions.json")[0]
        dados = json_de(f"{DDRAGON}/cdn/{versao}/data/en_US/champion/Veigar.json")["data"]["Veigar"]
    except Exception as e:
        relatorio["falhou"].append(f"lol/* (versão/dados do Veigar: {e})")
        return
    try:
        baixar(f"{DDRAGON}/cdn/{versao}/img/champion/Veigar.png", pasta / "veigar.png")
        relatorio["ok"].append("lol/veigar.png")
    except Exception as e:
        relatorio["falhou"].append(f"lol/veigar.png ({e})")
    for letra, skill in zip(ESPECIAIS_VEIGAR, dados["spells"]):
        nome = skill["image"]["full"]
        try:
            baixar(f"{DDRAGON}/cdn/{versao}/img/spell/{nome}", pasta / f"veigar_{letra.lower()}.png")
            relatorio["ok"].append(f"lol/veigar_{letra.lower()}.png")
        except Exception as e:
            relatorio["falhou"].append(f"lol/veigar_{letra.lower()}.png ({e})")
    # 18/12: passiva (ícone dos stacks do Veigar)
    try:
        baixar(f"{DDRAGON}/cdn/{versao}/img/passive/{dados['passive']['image']['full']}", pasta / "veigar_passive.png")
        relatorio["ok"].append("lol/veigar_passive.png")
    except Exception as e:
        relatorio["falhou"].append(f"lol/veigar_passive.png ({e})")
    lol_hd(relatorio)
    relatorio["nota"] = "missing_ping.png NÃO baixado: é arte da Riot. Usar assets/overlays/marca_interrogacao.png."


def _cdragon(caminho):
    """'/lol-game-data/assets/ASSETS/Characters/...png' → URL do CommunityDragon (caminhos em minúsculas)."""
    return CDRAGON + "/" + caminho.replace("/lol-game-data/assets/", "").lower()


def lol_hd(relatorio):
    """18/12: ícones em resolução maior do CommunityDragon (campeão, passiva e Q/W/E/R) em assets/lol/hd/."""
    pasta = ASSETS / "lol" / "hd"
    pasta.mkdir(parents=True, exist_ok=True)
    try:
        ch = json_de(f"{CDRAGON}/v1/champions/{VEIGAR_ID}.json")
    except Exception as e:
        relatorio["falhou"].append(f"lol/hd/* (dados do CommunityDragon: {e})")
        return
    alvos = {"veigar.png": f"{CDRAGON}/v1/champion-icons/{VEIGAR_ID}.png",
             "veigar_passive.png": _cdragon(ch["passive"]["abilityIconPath"])}
    for s in ch.get("spells", []):
        alvos[f"veigar_{s['spellKey'].lower()}.png"] = _cdragon(s["abilityIconPath"])
    for nome, url in alvos.items():
        try:
            baixar(url, pasta / nome)
            relatorio["ok"].append(f"lol/hd/{nome}")
        except Exception as e:
            relatorio["falhou"].append(f"lol/hd/{nome} ({e})")


def sfx(relatorio):
    pasta = ASSETS / "sfx"
    pasta.mkdir(parents=True, exist_ok=True)
    # Sintetizados no FFmpeg: sem licença de terceiros e sem links que possam quebrar.
    sons = {
        "pop.wav": "aevalsrc='sin(2*PI*(900+4000*t)*t)*exp(-30*t)':d=0.15:s=44100",
        "error.wav": "aevalsrc='0.5*(2*gt(sin(2*PI*180*t),0)-1)*exp(-4*t)':d=0.5:s=44100",
        "boom.wav": "aevalsrc='sin(2*PI*(120*exp(-6*t)+30)*t)*exp(-3*t)':d=1.2:s=44100",
    }
    for nome, expr in sons.items():
        destino = pasta / nome
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", expr, str(destino)],
                           capture_output=True, text=True)
        if r.returncode == 0 and destino.exists():
            relatorio["ok"].append(f"sfx/{nome} (sintetizado)")
        else:
            relatorio["falhou"].append(f"sfx/{nome} ({r.stderr.strip()[:120]})")


if __name__ == "__main__":
    rel = {"ok": [], "falhou": [], "nota": ""}
    emojis(rel)
    lol(rel)
    sfx(rel)
    print("OK:")
    for x in rel["ok"]:
        print("  +", x)
    print("FALHOU:" if rel["falhou"] else "Nenhuma falha.")
    for x in rel["falhou"]:
        print("  -", x)
    if rel["nota"]:
        print("Nota:", rel["nota"])
