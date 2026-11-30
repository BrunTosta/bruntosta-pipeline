"""Autorização do YouTube (OAuth).

Correr uma vez:  .venv\\Scripts\\python.exe scripts\\auth_youtube.py
Abre o navegador para o Bruno autorizar e guarda o token em config\\token.json.
Os outros scripts usam obter_credenciais(), que renova o token sozinho.
Nunca imprime o conteúdo do client_secret.json nem do token.json.
"""
import json
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

PASTA = Path(__file__).resolve().parent.parent
CLIENT_SECRET = PASTA / "config" / "client_secret.json"
TOKEN = PASTA / "config" / "token.json"

SCOPES = [
    "https://www.googleapis.com/auth/youtube",                # ler o canal, editar vídeos, thumbnails
    "https://www.googleapis.com/auth/youtube.upload",         # enviar vídeos
    "https://www.googleapis.com/auth/yt-analytics.readonly",  # métricas
    "https://www.googleapis.com/auth/youtube.force-ssl",      # faixas de legenda (CC em inglês, 03/11)
]


def _autorizar_no_navegador():
    if not CLIENT_SECRET.exists():
        raise SystemExit(f"Falta o ficheiro {CLIENT_SECRET}. Faz primeiro os passos da Fase 2.")
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
    print("A abrir o navegador para autorizares o acesso ao teu canal...")
    return flow.run_local_server(port=0, prompt="consent", access_type="offline",
                                 success_message="Autorizado! Podes fechar esta janela e voltar ao Claude.")


def _guardar(creds):
    TOKEN.write_text(creds.to_json(), encoding="utf-8")


class AutorizacaoVencida(SystemExit):
    pass


def obter_credenciais(interativo=True):
    """Devolve credenciais válidas, renovando ou pedindo nova autorização se preciso.
    interativo=False (12/11): nunca abre o navegador — se a autorização venceu, para com uma mensagem clara
    em vez de ficar à espera em silêncio (o envio de 11/11 travou assim)."""
    creds = None
    if TOKEN.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
        guardados = set(json.loads(TOKEN.read_text(encoding="utf-8")).get("scopes") or [])
        if guardados and not set(SCOPES) <= guardados:  # escopo novo na lista: autorizar outra vez
            print("Há uma permissão nova (legendas); é preciso autorizar de novo no navegador.")
            creds = None
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            _guardar(creds)
            return creds
        except RefreshError:
            # Em modo de teste, a Google invalida a autorização ao fim de 7 dias.
            print("A autorização expirou; é preciso autorizar de novo no navegador.")
    if not interativo:
        raise AutorizacaoVencida("AUTORIZAÇÃO DO YOUTUBE VENCIDA. Corre: .venv/Scripts/python.exe scripts/auth_youtube.py "
                                 "(abre o navegador para o Bruno autorizar) e depois repete o comando.")
    creds = _autorizar_no_navegador()
    _guardar(creds)
    return creds


if __name__ == "__main__":
    obter_credenciais()
    print(f"Token guardado em {TOKEN}. Ligação ao YouTube pronta.")
