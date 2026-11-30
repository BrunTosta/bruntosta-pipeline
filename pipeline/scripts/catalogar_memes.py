"""Catálogo do acervo de memes do Bruno (assets/memes, 10/11) → assets/memes/catalogo.json.

Cada arquivo ganha: tipo (sfx, video_meme, imagem_meme, gif, efeito, transicao, fundo, textura, cartao_final,
musica, software), duração (áudio/vídeo), tags tiradas do nome e travas:
- "tv_filme": cena/áudio de novela, TV, filme, anime ou trilha oficial (regra 10: nunca usar)
- "jogo_terceiro": som/imagem de outro jogo (Mario, Roblox...) — Nintendo e afins reclamam direitos
- "ofensivo": nome com insulto/preconceito (o YouTube penaliza; regra de textos do canal)
- "drogas": referência a drogas (o YouTube limita anúncios)
- "musica_sem_licenca": música sem licença comprovada (regra 9/11: não entra sozinha)
- "software": instaladores/plugins (nunca extrair nem executar)
"uso_auto": True só para o que a pipeline pode pôr sozinha (efeitos genéricos, transições e SFX curtos sem trava).
Memes de vídeo/imagem com pessoas ficam para escolha manual no projeto (campo "meme").

Uso: .venv/Scripts/python.exe scripts/catalogar_memes.py
"""
import json
import re
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MEMES = RAIZ / "assets" / "memes"
AUDIO = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac"}
VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".wmv", ".avi"}
IMAGEM = {".jpg", ".jpeg", ".png", ".webp", ".avif"}
SOFTWARE = {".rar", ".zip", ".7z", ".exe", ".msi", ".bat", ".dll"}

TRAVAS = {
    "tv_filme": ["novela", "globo", "nazare", "faustao", "silvio", "sbt", "bbb", "big brother", "chaves", "chapolin",
                 "datena", "ratinho", "jornal", "filme", "movie", "trailer", "soundtrack", " ost", "official",
                 "originally performed", "anime", "naruto", "dragon ball", "simpsons", "bob esponja", "spongebob",
                 "toy story", "disney", "pixar", "red dead", "marvel", "the office", "breaking bad", "talking tom",
                 "programa", "record tv", "band", "pica pau", "vlipsy", " sid ", "gojo", "jujutsu", "one piece",
                 "shrek", "era do gelo", "ice age", "killer queen", "jojo", "rick and morty", "family guy",
                 "south park", "pernalonga", "tom e jerry", "tom and jerry", "scooby", "ratimbum", "rato do castelo", "dona irene", "nhonho", "mutley", "rodrigo faro",
                 "didi", "alborghetti", "jontron", "risitas", "ze bola", "berg", "faro", "chaves", "kiko",
                 "seu madruga", "pica-pau", "renato aragao", "trapalhoes", "zorra", "casseta"],
    "jogo_terceiro": ["mario", "nintendo", "roblox", "pokemon", "zelda", "sonic", "minecraft", "gta", "fortnite",
                      "free fire", "doors"],
    "ofensivo": ["travesti", "gay", "viado", "bicha", "macaco", "retardado", "mongol", "estupr", "nazi", "hitler",
                 "sapatao", "traveco", "boiola", "preto fedido", "nigg", "negao", "crioulo", "favelado"],
    "drogas": ["crack", "cocaina", "maconha", "baseado", "droga"],
}


def norm(t):
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def tipo_de(p):
    pasta = norm(str(p.relative_to(MEMES).parent))
    ext = p.suffix.lower()
    if ext in SOFTWARE or "plugin" in pasta:
        return "software"
    if "musica" in pasta and ext in AUDIO:
        return "musica"
    if "transic" in pasta:
        return "transicao"
    if "efeitos de edicao" in pasta:
        return "efeito"
    if "background" in pasta or "videos sem copyright" in pasta or "aleatorio" in pasta:
        return "fundo"
    if "textura" in pasta or "thumb e video" in pasta:
        return "textura"
    if "intro de finais" in pasta:
        return "cartao_final"
    if ext in AUDIO:
        return "sfx"
    if ext == ".gif":
        return "gif"
    if ext in IMAGEM:
        return "imagem_meme"
    if ext in VIDEO:
        return "video_meme"
    return "outro"


def duracao(p):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                           capture_output=True, text=True, timeout=20)
        return round(float(r.stdout.strip()), 2)
    except Exception:
        return None


def item(p):
    tipo = tipo_de(p)
    nome = norm(p.stem)
    nome_l = " " + re.sub(r"[_\-\.\(\)\[\]]+", " ", nome) + " "
    travas = [t for t, chaves in TRAVAS.items() if any(c in nome_l for c in chaves)]
    if tipo == "musica" and "sem copy" not in norm(str(p.parent)):
        travas.append("musica_sem_licenca")
    elif tipo == "musica":
        travas.append("musica_sem_licenca")  # "sem copy" no nome da pasta não prova licença
    if tipo == "software":
        travas.append("software")
    dur = duracao(p) if p.suffix.lower() in AUDIO | VIDEO else None
    tags = sorted({w for w in re.findall(r"[a-z]{3,}", nome_l) if w not in {"mp3", "mp4", "meme", "memes", "efeito",
                                                                            "free", "download", "video", "som"}})
    auto = (not travas and ((tipo in {"efeito", "transicao"}) or (tipo == "sfx" and dur is not None and dur <= 3.0)))
    return {"arquivo": str(p.relative_to(MEMES)).replace("\\", "/"), "tipo": tipo, "duracao_s": dur, "tags": tags,
            "travas": travas, "uso_auto": auto}


def main():
    arquivos = [p for p in MEMES.rglob("*") if p.is_file() and p.name not in {"catalogo.json", "desktop.ini",
                                                                              "Thumbs.db"}]
    with ThreadPoolExecutor(8) as ex:
        itens = list(ex.map(item, arquivos))
    itens.sort(key=lambda x: (x["tipo"], x["arquivo"]))
    (MEMES / "catalogo.json").write_text(json.dumps(itens, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    print("Total:", len(itens))
    print("Por tipo:", dict(Counter(i["tipo"] for i in itens)))
    print("Travas:", dict(Counter(t for i in itens for t in i["travas"])))
    print("Uso automático:", sum(i["uso_auto"] for i in itens))
    return 0


if __name__ == "__main__":
    sys.exit(main())
