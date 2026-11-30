"""Muda a visibilidade de um vídeo já enviado (só com autorização do Bruno no chat).

Uso: .venv\\Scripts\\python.exe scripts\\mudar_visibilidade.py <video_id> public|private|unlisted
Confirma o resultado na API e atualiza a coluna privacidade_real em config\\historico.csv.
"""
import csv
import sys

from googleapiclient.discovery import build

from auth_youtube import obter_credenciais
from publicar_youtube import COLUNAS, HISTORICO


def mudar(video_id, privacidade):
    yt = build("youtube", "v3", credentials=obter_credenciais())
    atual = yt.videos().list(part="status", id=video_id).execute()["items"][0]["status"]
    status = {k: atual[k] for k in ("embeddable", "license", "publicStatsViewable") if k in atual}
    status["privacyStatus"] = privacidade
    status["selfDeclaredMadeForKids"] = atual.get("selfDeclaredMadeForKids", False)
    yt.videos().update(part="status", body={"id": video_id, "status": status}).execute()
    real = yt.videos().list(part="status", id=video_id).execute()["items"][0]["status"]["privacyStatus"]

    if HISTORICO.exists():
        with HISTORICO.open(encoding="utf-8-sig", newline="") as f:
            linhas = list(csv.DictReader(f))
        for l in linhas:
            if l["video_id"] == video_id:
                l["privacidade_real"] = real
                l["estado"] = "publicado" if real == "public" else l["estado"]
        with HISTORICO.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUNAS)
            w.writeheader()
            w.writerows(linhas)
    return real


if __name__ == "__main__":
    vid, priv = sys.argv[1], sys.argv[2]
    if priv not in ("public", "private", "unlisted"):
        raise SystemExit("privacidade: public, private ou unlisted")
    real = mudar(vid, priv)
    print(f"{vid}: pedido {priv} → agora {real}" + ("" if real == priv else "  (o YouTube não aceitou a mudança)"))
