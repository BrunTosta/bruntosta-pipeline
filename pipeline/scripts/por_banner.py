"""Envia o banner do canal pela API (channelBanners.insert + channels.update).

Uso: .venv\\Scripts\\python.exe scripts\\por_banner.py [recursos\\marca\\banner_final.jpg]
Só com aprovação do Bruno. Mantém o resto das definições de branding (descrição, palavras-chave...):
o channels.update com part=brandingSettings substitui o bloco inteiro, por isso lê-se primeiro e só se troca a imagem.
"""
import sys
from pathlib import Path

from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from auth_youtube import obter_credenciais

PASTA = Path(__file__).resolve().parent.parent


def por_banner(ficheiro):
    yt = build("youtube", "v3", credentials=obter_credenciais())
    url = yt.channelBanners().insert(media_body=MediaFileUpload(str(ficheiro), mimetype="image/jpeg")).execute()["url"]
    canal = yt.channels().list(part="brandingSettings", mine=True).execute()["items"][0]
    branding = canal["brandingSettings"]
    branding["image"] = {"bannerExternalUrl": url}
    yt.channels().update(part="brandingSettings", body={"id": canal["id"], "brandingSettings": branding}).execute()
    depois = yt.channels().list(part="brandingSettings", mine=True).execute()["items"][0]["brandingSettings"]
    ok = depois.get("image", {}).get("bannerExternalUrl") == url
    mantida = depois.get("channel", {}).get("description") == branding.get("channel", {}).get("description")
    print(f"banner {'aplicado' if ok else 'NÃO confirmado'} · descrição {'mantida' if mantida else 'ALTERADA!'}")
    return ok


if __name__ == "__main__":
    por_banner(Path(sys.argv[1]) if len(sys.argv) > 1 else PASTA / "recursos" / "marca" / "banner_final.jpg")
