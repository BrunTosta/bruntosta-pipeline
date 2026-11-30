"""Organiza o perfil do canal: playlists, palavras-chave, trailer para não inscritos e secções da página inicial.

Uso: .venv\\Scripts\\python.exe scripts\\organizar_canal.py
Só com aprovação do Bruno (aprovado a 2026-10-31). Pode correr-se várias vezes: playlists e vídeos que já existem
são saltados. Se a quota diária da API acabar (10.000 unidades; cada vídeo numa playlist custa 50), para e
continua no dia seguinte a partir de onde ficou.
"""
import sys

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from auth_youtube import obter_credenciais

PLAYLISTS = [
    ("Melhores jogadas de LoL (Shorts)",
     "Multikills, outplays e as reações do Bruno em menos de 30 segundos. Veigar, Miss Fortune e mais, no EUW.",
     ["28IGl5Gx3II", "ofTJ9sVEepQ", "IHoIgDmAjks", "mHgpGxSesRs", "TOaws1yibgI", "kXunNXLVZB8", "ddfZPtowr74",
      "qHhu3TiiVpE", "BF70m22uQwE", "liMwaoQP1qQ", "MRjwkbvG9fA", "48tqCEwNG34", "d5IzyS6CXHk", "1-v9bKahA7s",
      "IYeUt7-FFkc", "UiLErayjjQ8", "pnNPzr1sy6k", "ETw2ZdC-q2g", "qRtbLLmz1u4", "SAux0eIlX_E", "1S3MJOT-kpo",
      "hs0zFA8W8E4", "HPL9RZELJVs"]),
    ("Veigar — melhores partidas (ADC e MID)",
     "Veigar fora da meta: ADC na bot lane e MID, no Esmeralda EUW. Builds, stacks e muito dano. "
     "Série 'Veigar ADC do Esmeralda ao Diamante'.",
     ["XdCUn1AaX_Q", "GLoPRDtLsD4", "dT5XrqgqYp0", "L3xcwt6krpM", "KLy3h4nfK_8"]),
    ("Miss Fortune — melhores partidas",
     "Miss Fortune ADC na SoloQ do EUW: triple kills, quadra kills e as viradas (e as derrotas) mais malucas.",
     ["4GhTlrijp1A", "7g0gEri4RnQ", "r0pju7okSx8", "sdq2dk9zMsY", "1Qi2AzCkHYo", "SNuWJmG4HdE", "EFxURukIqd4"]),
    ("Partidas completas de LoL (sem cortes)",
     "Partidas inteiras de Veigar e Miss Fortune na SoloQ do EUW, do início ao Nexus, com comentário do Bruno.",
     ["GLoPRDtLsD4", "dT5XrqgqYp0", "7g0gEri4RnQ", "L3xcwt6krpM", "KLy3h4nfK_8", "1Qi2AzCkHYo", "SNuWJmG4HdE"]),
]
PALAVRAS_CHAVE = ('Veigar "Veigar ADC" "Veigar mid" "League of Legends" LoL "LoL Brasil" "LoL PT-BR" EUW SoloQ '
                  '"Miss Fortune" "melhores jogadas LoL" "gameplay LoL" Esmeralda BrunTosta')
TRAILER = "7g0gEri4RnQ"  # "Dei TRIPLE KILL de Miss Fortune... e perdemos?!" — o vídeo com mais horas


PLAYLIST_SHORTS, PLAYLIST_VEIGAR, PLAYLIST_MF, PLAYLIST_COMPLETAS = (p[0] for p in PLAYLISTS)


def playlists_para(tipo, campeao):
    """Para onde vai um vídeo novo: Shorts → melhores jogadas; longos → playlist do campeão (se houver)."""
    if tipo == "short":
        return [PLAYLIST_SHORTS]
    return {"veigar": [PLAYLIST_VEIGAR], "miss fortune": [PLAYLIST_MF]}.get((campeao or "").lower(), [])


def adicionar(yt, titulo_playlist, video_id):
    """Põe o vídeo no início da playlist (mais recente primeiro). Devolve False se a playlist não existir."""
    existentes = {p["snippet"]["title"]: p["id"] for p in todos(yt.playlists().list, part="snippet", mine=True, maxResults=50)}
    if titulo_playlist not in existentes:
        return False
    yt.playlistItems().insert(part="snippet", body={"snippet": {
        "playlistId": existentes[titulo_playlist], "position": 0,
        "resourceId": {"kind": "youtube#video", "videoId": video_id}}}).execute()
    return True


def todos(pedido_fn, **kw):
    itens, tok = [], None
    while True:
        r = pedido_fn(pageToken=tok, **kw).execute()
        itens += r.get("items", [])
        tok = r.get("nextPageToken")
        if not tok:
            return itens


def main():
    yt = build("youtube", "v3", credentials=obter_credenciais())
    canal = yt.channels().list(part="brandingSettings", mine=True).execute()["items"][0]

    # 1. palavras-chave + trailer (o update substitui o bloco inteiro: ler, mudar só isto, voltar a gravar)
    branding = canal["brandingSettings"]
    branding.setdefault("channel", {}).update({"keywords": PALAVRAS_CHAVE, "unsubscribedTrailer": TRAILER})
    yt.channels().update(part="brandingSettings", body={"id": canal["id"], "brandingSettings": branding}).execute()
    print("palavras-chave e trailer: aplicados")

    # 2. playlists
    existentes = {p["snippet"]["title"]: p["id"] for p in todos(yt.playlists().list, part="snippet", mine=True, maxResults=50)}
    ids = []
    for titulo, descricao, videos in PLAYLISTS:
        pid = existentes.get(titulo)
        if pid:
            ja = {i["contentDetails"]["videoId"] for i in todos(yt.playlistItems().list, part="contentDetails",
                                                                  playlistId=pid, maxResults=50)}
        else:  # acabada de criar: a API ainda não a lista (dá 404), e está vazia
            pid = yt.playlists().insert(part="snippet,status", body={
                "snippet": {"title": titulo, "description": descricao, "defaultLanguage": "pt-BR"},
                "status": {"privacyStatus": "public"}}).execute()["id"]
            print(f"playlist criada: {titulo}")
            ja = set()
        ids.append(pid)
        novos = [v for v in videos if v not in ja]
        for v in novos:
            yt.playlistItems().insert(part="snippet", body={"snippet": {
                "playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": v}}}).execute()
        print(f"  {titulo}: +{len(novos)} vídeos ({len(ja) + len(novos)} no total)")

    # 3. secções da página inicial: uma por playlist, logo a seguir aos vídeos recentes
    ja_secoes = {s["contentDetails"]["playlists"][0] for s in
                 yt.channelSections().list(part="contentDetails", mine=True).execute().get("items", [])
                 if s.get("contentDetails", {}).get("playlists")}
    for pos, pid in enumerate(ids, 1):
        if pid not in ja_secoes:
            yt.channelSections().insert(part="snippet,contentDetails", body={
                "snippet": {"type": "singlePlaylist", "position": pos}, "contentDetails": {"playlists": [pid]}}).execute()
            print(f"secção criada na página inicial (posição {pos})")
    print("FEITO")


if __name__ == "__main__":
    try:
        main()
    except HttpError as e:
        if "quota" in str(e).lower():
            sys.exit("A quota diária da API do YouTube acabou. Corre outra vez amanhã depois das 08:00 (Lisboa): "
                     "continua de onde parou.")
        raise
