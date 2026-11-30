"""Localização EN/ES dos 4 vídeos de 17/11 (aprovado pelo Bruno: "Aprovado, EN e ES") + legendas CC pt-BR e en no longo.
Avulso. Uso: .venv\\Scripts\\python.exe -X utf8 scripts\\localizar_17-11.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from auth_youtube import obter_credenciais

RAIZ = Path(__file__).resolve().parent.parent
LONGO = "5jF-E84km6I"
CAPS = "0:00 {a}\n0:20 {b}\n2:10 {c}\n4:16 {d}\n7:39 {e}\n10:46 {f}"
T = {
    LONGO: {
        "en": ("My AI warned me about Zed and I didn't listen | Veigar MID with Rita",
               "I played a full game of Veigar mid with Rita, my AI duo, hanging out with me: she teaches me English before the game, warns me about every Darius gank… and I swore I was strong. Victory 4/5/5 against a 7/5/2 Zed.\n\n🎮 Veigar MID · EUW · victory 4/5/5\n🇬🇧 English subtitles available (turn on CC)\n🤖 Rita's voice is AI-generated (synthetic voice). Every line is real from the game.\n🎵 Music: YouTube Audio Library\n\n"
               + CAPS.format(a="Intro", b="Before the game", c="Rita the teacher", d="Zed vs Darius", e="Turning the game around", f="The ending")
               + "\n\n#LeagueOfLegends #LoL #Veigar"),
        "es": ("La IA me avisó del Zed y no la escuché | Veigar MID con Rita",
               "Jugué una partida entera de Veigar mid con Rita, mi dúo de IA: me enseña inglés antes de la partida, me avisa de cada gank del Darius… y yo jurando que era fuerte. Victoria 4/5/5 contra un Zed 7/5/2.\n\n🎮 Veigar MID · EUW · victoria 4/5/5\n🤖 La voz de Rita es generada por IA (voz sintética). Todas las frases son reales de la partida.\n🎵 Música: Biblioteca de Audio de YouTube\n\n"
               + CAPS.format(a="Inicio", b="Antes de la partida", c="Rita la profesora", d="Zed vs Darius", e="Dándole la vuelta", f="El final")
               + "\n\n#LeagueOfLegends #LoL #Veigar"),
    },
    "RumGCTzpWpc": {
        "en": ("The AI said I didn't die… 30 seconds later 💀 #Shorts",
               "\"You didn't die, you're alive with 38% health.\" 30 seconds later…\n\n🎮 Veigar MID · EUW\n🎥 Full game: https://youtu.be/5jF-E84km6I\n🤖 Rita's voice is AI-generated.\n🎵 Music: YouTube Audio Library · Stickers: Twemoji (CC-BY 4.0)\n\n#LeagueOfLegends #LoL #Veigar #Shorts"),
        "es": ("La IA dijo que no morí… 30 segundos después 💀 #Shorts",
               "\"No moriste, estás vivo con 38% de vida.\" 30 segundos después…\n\n🎮 Veigar MID · EUW\n🎥 Partida completa: https://youtu.be/5jF-E84km6I\n🤖 La voz de Rita es generada por IA.\n🎵 Música: Biblioteca de Audio de YouTube · Stickers: Twemoji (CC-BY 4.0)\n\n#LeagueOfLegends #LoL #Veigar #Shorts"),
    },
    "eGznR_GQIw8": {
        "en": ("I told the AI I'm strong… she warned me 🤡 #Shorts",
               "Rita warned me Zed would make it tough. I said I was strong. Guess what happened.\n\n🎮 Veigar MID · EUW · victory\n🎥 Full game: https://youtu.be/5jF-E84km6I\n🤖 Rita's voice is AI-generated.\n🎵 Music: YouTube Audio Library · Stickers: Twemoji (CC-BY 4.0)\n\n#LeagueOfLegends #LoL #Veigar #Shorts"),
        "es": ("Le dije a la IA que soy fuerte… ella avisó 🤡 #Shorts",
               "Rita avisó que el Zed lo iba a complicar. Yo dije que era fuerte. Adivina.\n\n🎮 Veigar MID · EUW · victoria\n🎥 Partida completa: https://youtu.be/5jF-E84km6I\n🤖 La voz de Rita es generada por IA.\n🎵 Música: Biblioteca de Audio de YouTube · Stickers: Twemoji (CC-BY 4.0)\n\n#LeagueOfLegends #LoL #Veigar #Shorts"),
    },
    "6Qvjar_xTIE": {
        "en": ("\"Zed is going to die right now\"… my AI shut me down live 😂 #Shorts",
               "Me predicting the future, Rita bringing reality.\n\n🎮 Veigar MID · EUW\n🎥 Full game: https://youtu.be/5jF-E84km6I\n🤖 Rita's voice is AI-generated.\n🎵 Music: YouTube Audio Library · Stickers: Twemoji (CC-BY 4.0)\n\n#LeagueOfLegends #LoL #Veigar #Shorts"),
        "es": ("\"El Zed va a morir ahora\"… mi IA me cortó en vivo 😂 #Shorts",
               "Yo prediciendo el futuro, Rita trayendo la realidad.\n\n🎮 Veigar MID · EUW\n🎥 Partida completa: https://youtu.be/5jF-E84km6I\n🤖 La voz de Rita es generada por IA.\n🎵 Música: Biblioteca de Audio de YouTube · Stickers: Twemoji (CC-BY 4.0)\n\n#LeagueOfLegends #LoL #Veigar #Shorts"),
    },
}


def srt_en():
    pt = (RAIZ / "saida" / "longo_2026-11-17" / "legendas_pt-BR.srt").read_text(encoding="utf-8").strip().split("\n\n")
    en = {}
    for ln in (RAIZ / "trabalho" / "longo_davinci_2026-11-17" / "en_linhas.txt").read_text(encoding="utf-8").splitlines():
        i, tx = ln.split("|", 1)
        en[int(i)] = tx[:1].upper() + tx[1:]
    blocos = []
    for b in pt:
        num, tempo, *_ = b.split("\n")
        blocos.append(f"{num}\n{tempo}\n{en[int(num)]}")
    dest = RAIZ / "saida" / "longo_2026-11-17" / "legendas_en.srt"
    dest.write_text("\n\n".join(blocos) + "\n", encoding="utf-8")
    return dest


def main():
    yt = build("youtube", "v3", credentials=obter_credenciais(interativo=False))
    for vid, langs in T.items():
        v = yt.videos().list(part="snippet,localizations", id=vid).execute()["items"][0]
        sn = v["snippet"]
        loc = dict(v.get("localizations", {}))
        for k, (ti, de) in langs.items():
            assert len(ti) <= 100, ti
            loc[k] = {"title": ti, "description": de}
        corpo = {"id": vid, "snippet": {"title": sn["title"], "description": sn["description"], "tags": sn.get("tags", []),
                                        "categoryId": sn["categoryId"], "defaultLanguage": sn.get("defaultLanguage", "pt-BR"),
                                        "defaultAudioLanguage": sn.get("defaultAudioLanguage", "pt-BR")},
                 "localizations": loc}
        yt.videos().update(part="snippet,localizations", body=corpo).execute()
        print(vid, "localizações:", sorted(loc))
    en = srt_en()
    existentes = {c["snippet"]["language"] for c in yt.captions().list(part="snippet", videoId=LONGO).execute().get("items", [])}
    for lang, nome, arq in (("pt-BR", "Português", RAIZ / "saida" / "longo_2026-11-17" / "legendas_pt-BR.srt"), ("en", "English", en)):
        if lang in existentes:
            print("legenda", lang, "já existe")
            continue
        yt.captions().insert(part="snippet", body={"snippet": {"videoId": LONGO, "language": lang, "name": nome, "isDraft": False}},
                             media_body=MediaFileUpload(str(arq), mimetype="application/octet-stream")).execute()
        print("legenda", lang, "ok")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
