"""Login OAuth do app Restream "BrunTosta" (18/12). Abre o navegador, o Bruno clica em Allow, guarda o token.
Uso: .venv\\Scripts\\python.exe scripts\\restream_auth.py        (login, uma vez)
     from restream_auth import token_valido                     (devolve access token, renova sozinho)
Segredos: config/restream_secret.txt e config/restream_token.json — nunca mostrar."""
import json, secrets, time, threading, webbrowser, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import requests

PASTA = Path(__file__).resolve().parent.parent
CLIENT_ID = "74232b0b-bc7c-488b-922b-df364e46d61b"
SECRET = PASTA / "config" / "restream_secret.txt"
TOKEN = PASTA / "config" / "restream_token.json"
REDIRECT = "http://localhost:8765/callback"
URL_TOKEN = "https://api.restream.io/oauth/token"


def _pede(dados):
    r = requests.post(URL_TOKEN, data=dados, auth=(CLIENT_ID, SECRET.read_text(encoding="utf-8-sig").strip()), timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"Restream recusou o token: {r.status_code} {r.text[:200]}")
    t = r.json(); t["obtido_em"] = time.time()
    TOKEN.write_text(json.dumps(t), encoding="utf-8")
    return t


def token_valido():
    t = json.loads(TOKEN.read_text(encoding="utf-8"))
    if time.time() > t["obtido_em"] + int(t.get("expires_in", 3600)) - 300:
        t = _pede({"grant_type": "refresh_token", "refresh_token": t["refresh_token"]})
    return t["access_token"]


def login():
    estado = secrets.token_urlsafe(16); res = {}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            res.update({k: v[0] for k, v in q.items()})
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
            ok = res.get("code") and res.get("state") == estado
            self.wfile.write(("<h2>Restream ligado. Pode fechar esta aba.</h2>" if ok else
                              "<h2>Não autorizou (ou deu erro). Pode fechar.</h2>").encode("utf-8"))

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 8765), H)
    url = ("https://api.restream.io/login?" + urllib.parse.urlencode(
        {"response_type": "code", "client_id": CLIENT_ID, "redirect_uri": REDIRECT, "state": estado}))
    print("Abrindo o navegador para o login do Restream...", flush=True)
    webbrowser.open(url)
    fim = time.time() + 600
    while not res and time.time() < fim:
        srv.timeout = 5; srv.handle_request()
    if not res.get("code") or res.get("state") != estado:
        raise SystemExit("Login não concluído (negado, expirou ou state diferente).")
    t = _pede({"grant_type": "authorization_code", "redirect_uri": REDIRECT, "code": res["code"]})
    print("OK: token salvo. Permissões:", t.get("scope"), flush=True)


if __name__ == "__main__":
    login()
