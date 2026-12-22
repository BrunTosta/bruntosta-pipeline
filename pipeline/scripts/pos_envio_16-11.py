"""Pós-envio do longo de 16/11 (avulso): título/descrição em inglês (localização) + legendas CC pt-BR e en.
Uso: .venv\\Scripts\\python.exe scripts\\pos_envio_16-11.py <video_id>
Só roda depois do lote aprovado (saida/lote_2026-11-16_coaches.json)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from auth_youtube import obter_credenciais

RAIZ = Path(__file__).resolve().parent.parent
SRT = RAIZ / "saida" / "longo_2026-11-16"

TITULO_EN = "I played LoL with 2 AIs and they taught me English | Veigar ADC"
DESC_EN = (
    "I played a full game of Veigar ADC with two AIs hanging out with me: Rito gives tips and translates the chat, "
    "Gomes calls every kill. Halfway through it turned into an English class on the Rift. Victory, 11/1/8.\n\n"
    "🎮 Veigar ADC · EUW · victory 11/1/8\n"
    "🇬🇧 Subtitles in English and Portuguese (turn on CC)\n"
    "🤖 Rito's and Gomes's voices are AI-generated (synthetic voice). Every line is real from the game.\n"
    "🎵 Music: YouTube Audio Library\n\n"
    "0:00 Intro\n0:13 English class on the Rift\n3:16 The twins\n5:33 Veigar scaled\n8:17 What an incredible fight\n\n"
    "#LeagueOfLegends #LoL #Veigar"
)


def main(video_id):
    yt = build("youtube", "v3", credentials=obter_credenciais(interativo=False))
    v = yt.videos().list(part="snippet,localizations", id=video_id).execute()["items"][0]
    sn = v["snippet"]
    corpo = {"id": video_id,
             "snippet": {"title": sn["title"], "description": sn["description"], "tags": sn.get("tags", []),
                         "categoryId": sn["categoryId"], "defaultLanguage": "pt-BR",
                         "defaultAudioLanguage": sn.get("defaultAudioLanguage", "pt-BR")},
             "localizations": {**v.get("localizations", {}), "en": {"title": TITULO_EN, "description": DESC_EN}}}
    yt.videos().update(part="snippet,localizations", body=corpo).execute()
    print("localização en: ok")

    existentes = {c["snippet"]["language"] for c in
                  yt.captions().list(part="snippet", videoId=video_id).execute().get("items", [])}
    for lang, nome, arq in (("pt-BR", "Português", "legendas_pt-BR.srt"), ("en", "English", "legendas_en.srt")):
        if lang in existentes:
            print(f"legenda {lang}: já existe")
            continue
        yt.captions().insert(part="snippet",
                             body={"snippet": {"videoId": video_id, "language": lang, "name": nome, "isDraft": False}},
                             media_body=MediaFileUpload(str(SRT / arq), mimetype="application/octet-stream")).execute()
        print(f"legenda {lang}: ok")


if __name__ == "__main__":
    main(sys.argv[1])
