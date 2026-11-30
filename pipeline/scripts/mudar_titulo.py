"""Muda o título de um vídeo já publicado (só com autorização do Bruno no chat).

Uso: .venv\\Scripts\\python.exe scripts\\mudar_titulo.py <video_id> "<novo título>"
Mantém descrição, tags, categoria e idiomas; confirma na API e atualiza config\\historico.csv.
"""
import csv
import sys
import time

import rede_ipv4  # noqa: F401  (21/11: IPv6 pendurado nesta rede)
from googleapiclient.discovery import build

from auth_youtube import obter_credenciais
from publicar_youtube import COLUNAS, HISTORICO


def mudar(video_id, titulo):
    if len(titulo) > 100 or "<" in titulo or ">" in titulo:
        raise SystemExit("Título inválido (máx. 100 caracteres, sem < ou >).")
    yt = build("youtube", "v3", credentials=obter_credenciais())
    sn = yt.videos().list(part="snippet", id=video_id).execute()["items"][0]["snippet"]
    antigo = sn["title"]
    novo = {k: sn[k] for k in ("description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage") if k in sn}
    novo["title"] = titulo
    yt.videos().update(part="snippet", body={"id": video_id, "snippet": novo}).execute()
    for _ in range(6):  # a API demora uns segundos a devolver o título novo
        real = yt.videos().list(part="snippet", id=video_id).execute()["items"][0]["snippet"]["title"]
        if real == titulo:
            break
        time.sleep(3)

    if HISTORICO.exists():
        with HISTORICO.open(encoding="utf-8-sig", newline="") as f:
            linhas = list(csv.DictReader(f))
        for l in linhas:
            if l["video_id"] == video_id:
                l["titulo"] = real
        with HISTORICO.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUNAS)
            w.writeheader()
            w.writerows(linhas)
    return antigo, real


def mudar_descricao(video_id, descricao):
    """21/11: troca só a descrição (mantém título, tags, categoria), com backup do snippet antigo em
    config/backup_metadados/<id>_<data>.json, e confirma na API."""
    import json
    from datetime import datetime
    from pathlib import Path
    if len(descricao) > 5000 or "<" in descricao or ">" in descricao:
        raise SystemExit("Descrição inválida (máx. 5000 caracteres, sem < ou >).")
    yt = build("youtube", "v3", credentials=obter_credenciais())
    sn = yt.videos().list(part="snippet", id=video_id).execute()["items"][0]["snippet"]
    pasta = Path(__file__).resolve().parent.parent / "config" / "backup_metadados"
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / f"{video_id}_{datetime.now():%Y%m%d_%H%M%S}.json").write_text(json.dumps(sn, ensure_ascii=False, indent=1),
                                                                          encoding="utf-8")
    novo = {k: sn[k] for k in ("title", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage") if k in sn}
    novo["description"] = descricao
    yt.videos().update(part="snippet", body={"id": video_id, "snippet": novo}).execute()
    for _ in range(6):
        real = yt.videos().list(part="snippet", id=video_id).execute()["items"][0]["snippet"]["description"]
        if real == descricao:
            return sn["description"], real
        time.sleep(3)
    return sn["description"], real


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[2] == "--descricao":   # mudar_titulo.py <id> --descricao arquivo.txt
        from pathlib import Path
        antigo, real = mudar_descricao(sys.argv[1], Path(sys.argv[3]).read_text(encoding="utf-8").strip())
        print(f"ANTES:\n{antigo}\n\nAGORA:\n{real}")
    else:
        antigo, real = mudar(sys.argv[1], sys.argv[2])
        print(f"antes:  {antigo}\nagora:  {real}")
