"""Teste da ligação: lista os últimos N vídeos do canal com visualizações, gostos e duração.

Uso: .venv\\Scripts\\python.exe scripts\\listar_videos.py [N]
"""
import re
import sys

from googleapiclient.discovery import build

from auth_youtube import obter_credenciais


def duracao_legivel(iso):
    """Converte 'PT1M5S' em '1:05'."""
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return iso
    d, h, mi, s = (int(x or 0) for x in m.groups())
    h += d * 24
    return f"{h}:{mi:02d}:{s:02d}" if h else f"{mi}:{s:02d}"


def main(n=10):
    yt = build("youtube", "v3", credentials=obter_credenciais())

    canal = yt.channels().list(part="snippet,contentDetails,statistics", mine=True).execute()["items"][0]
    print(f"Canal: {canal['snippet']['title']}  |  inscritos: {canal['statistics'].get('subscriberCount', '?')}")
    uploads = canal["contentDetails"]["relatedPlaylists"]["uploads"]

    itens = yt.playlistItems().list(part="contentDetails", playlistId=uploads, maxResults=n).execute()["items"]
    ids = [i["contentDetails"]["videoId"] for i in itens]
    videos = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids)).execute()["items"]

    print(f"\n{'Data':10}  {'Dur.':>7}  {'Views':>7}  {'Gostos':>6}  Título")
    for v in videos:
        st = v["statistics"]
        print(f"{v['snippet']['publishedAt'][:10]}  {duracao_legivel(v['contentDetails']['duration']):>7}  "
              f"{st.get('viewCount', '0'):>7}  {st.get('likeCount', '-'):>6}  {v['snippet']['title']}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
