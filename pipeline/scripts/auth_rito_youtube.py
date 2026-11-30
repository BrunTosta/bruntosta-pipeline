"""Autoriza exclusivamente a leitura do canal/chat para o Rito Inteligente.

Executar manualmente abre o navegador; o token fica separado do token de publicação.
"""
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

PASTA = Path(__file__).resolve().parent.parent
CLIENT_SECRET = PASTA / "config" / "client_secret.json"
TOKEN = PASTA / "config" / "rito_youtube_readonly_token.json"
ESCOPO = ["https://www.googleapis.com/auth/youtube.readonly"]


def autorizar():
    if not CLIENT_SECRET.exists():
        raise SystemExit("Falta a configuração OAuth do YouTube; não foi iniciada nenhuma autorização.")
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), ESCOPO)
    credenciais = flow.run_local_server(port=0, prompt="consent", access_type="offline",
                                        success_message="Rito autorizado para leitura. Pode fechar esta janela.")
    TOKEN.write_text(credenciais.to_json(), encoding="utf-8")
    print("Autorização de leitura criada para o Rito.")


if __name__ == "__main__":
    autorizar()
