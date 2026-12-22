"""Reconcilia config/historico.csv com o canal no YouTube — SOMENTE LEITURA (18/12, Bloco 5).

Uso: .venv\\Scripts\\python.exe scripts\\sincronizar_canal.py [--dry-run]

Não existe modo de escrita: o script só lê a API (videos, playlistItems, commentThreads, liveBroadcasts) e grava
um relatório local em relatorios/sincronizar_canal_AAAA-MM-DD.md (+ .json). Nada muda no canal.

Lista:
  - vídeos do canal que não estão no histórico e linhas do histórico que não estão mais no canal;
  - vídeos sem nenhum comentário do próprio canal (a API não diz se um comentário está FIXADO: conferir no Studio);
  - alertas B10 nos títulos (scripts/textos.py validar_embalagem_b10);
  - lives curtas (< 2 min) ou duplicadas (mesmo título no mesmo dia) que poluem a aba Ao Vivo.
"""
import csv
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import textos  # noqa: E402

PASTA = Path(__file__).resolve().parent.parent
HISTORICO = PASTA / "config" / "historico.csv"
TOKEN = PASTA / "config" / "token.json"
SAIDA = PASTA / "relatorios"
LIVE_CURTA_S = 120


def _yt():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=Credentials.from_authorized_user_file(str(TOKEN)))


def segundos(iso):
    """'PT1H2M3S' → 3723."""
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def historico():
    if not HISTORICO.exists():
        return {}
    with HISTORICO.open(encoding="utf-8-sig", newline="") as f:
        return {l["video_id"]: l for l in csv.DictReader(f) if l.get("video_id")}


def videos_do_canal(yt):
    canal = yt.channels().list(part="id,contentDetails,snippet", mine=True).execute()["items"][0]
    uploads = canal["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, token = [], None
    while True:
        r = yt.playlistItems().list(part="contentDetails", playlistId=uploads, maxResults=50, pageToken=token).execute()
        ids += [i["contentDetails"]["videoId"] for i in r["items"] if i["contentDetails"]["videoId"] not in ids]
        token = r.get("nextPageToken")
        if not token:
            break
    vids = []
    for k in range(0, len(ids), 50):
        r = yt.videos().list(part="snippet,contentDetails,statistics,status,liveStreamingDetails",
                             id=",".join(ids[k:k + 50])).execute()
        vids += r["items"]
    return canal["id"], vids


def comentou(yt, video_id, canal_id):
    """True se o próprio canal tem comentário de topo; None se os comentários estão desligados."""
    try:
        r = yt.commentThreads().list(part="snippet", videoId=video_id, maxResults=100, order="time").execute()
    except Exception:
        return None
    return any(t["snippet"]["topLevelComment"]["snippet"].get("authorChannelId", {}).get("value") == canal_id
               for t in r.get("items", []))


def tipo_de(v):
    if v.get("liveStreamingDetails"):
        return "live"
    dur = segundos(v["contentDetails"]["duration"])
    titulo = v["snippet"]["title"].lower()
    return "short" if dur <= 180 and ("#shorts" in titulo or "#shorts" in v["snippet"].get("description", "").lower()
                                      or dur <= 60) else "longo"


def main():
    yt = _yt()
    canal_id, vids = videos_do_canal(yt)
    hist = historico()
    no_canal = {v["id"] for v in vids}
    rel = {"quando": datetime.now().isoformat(timespec="seconds"), "somente_leitura": True,
           "videos_no_canal": len(vids), "linhas_no_historico": len(hist),
           "fora_do_historico": [], "historico_sem_video": [], "sem_comentario_do_canal": [],
           "alertas_b10": [], "lives_curtas_ou_duplicadas": []}
    for vid, l in hist.items():
        if vid not in no_canal:
            rel["historico_sem_video"].append({"video_id": vid, "titulo": l.get("titulo"), "data": l.get("data_upload")})
    lives_por_dia = {}
    for v in vids:
        sn, st = v["snippet"], v.get("statistics", {})
        tipo = tipo_de(v)
        base = {"video_id": v["id"], "tipo": tipo, "titulo": sn["title"], "publicado": sn["publishedAt"][:10],
                "views": int(st.get("viewCount", 0)), "comentarios": int(st.get("commentCount", 0)),
                "privacidade": v["status"]["privacyStatus"]}
        if v["id"] not in hist and tipo != "live":
            rel["fora_do_historico"].append(base)
        if tipo == "live":
            lsd = v["liveStreamingDetails"]
            ini, fim = lsd.get("actualStartTime"), lsd.get("actualEndTime")
            dur = (datetime.fromisoformat(fim.replace("Z", "+00:00")) - datetime.fromisoformat(ini.replace("Z", "+00:00"))
                   ).total_seconds() if ini and fim else segundos(v["contentDetails"]["duration"])
            base["duracao_s"] = int(dur)
            lives_por_dia.setdefault((sn["title"].strip().lower(), (ini or sn["publishedAt"])[:10]), []).append(base)
            if 0 < dur < LIVE_CURTA_S:
                rel["lives_curtas_ou_duplicadas"].append({**base, "motivo": f"live curta ({int(dur)} s)"})
            continue
        probs = textos.validar_embalagem_b10(sn["title"], "", sn.get("description", ""), tipo)
        if probs:
            rel["alertas_b10"].append({**base, "problemas": probs})
        if v["status"]["privacyStatus"] == "public" and sn["publishedAt"][:10] >= "2026-11-15":
            c = comentou(yt, v["id"], canal_id)
            if c is False:
                rel["sem_comentario_do_canal"].append(base)
    for (_, dia), grupo in lives_por_dia.items():
        if len(grupo) > 1:
            for g in grupo:
                rel["lives_curtas_ou_duplicadas"].append({**g, "motivo": f"{len(grupo)} lives com o mesmo título em {dia}"})

    SAIDA.mkdir(exist_ok=True)
    hoje = date.today().isoformat()
    (SAIDA / f"sincronizar_canal_{hoje}.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")
    md = [f"# Sincronização do canal — {hoje} (somente leitura: nada foi mudado no YouTube)",
          f"{rel['videos_no_canal']} vídeos no canal · {rel['linhas_no_historico']} no histórico local\n"]
    secoes = [("Fora do histórico local", "fora_do_historico"), ("No histórico mas não no canal", "historico_sem_video"),
              ("Sem comentário do canal (publicados desde 15/11; fixar confere-se no Studio)", "sem_comentario_do_canal"),
              ("Alertas B10 no título/descrição", "alertas_b10"),
              ("Lives curtas ou duplicadas (aba Ao Vivo)", "lives_curtas_ou_duplicadas")]
    for titulo, chave in secoes:
        md.append(f"## {titulo} ({len(rel[chave])})")
        for x in rel[chave]:
            extra = "; ".join(x.get("problemas", [])) or x.get("motivo", "")
            md.append(f"- `{x['video_id']}` {x.get('publicado', x.get('data', ''))} · {x.get('views', '')} views · "
                      f"{x.get('titulo', '')}" + (f" — {extra}" if extra else ""))
        md.append("")
    arq = SAIDA / f"sincronizar_canal_{hoje}.md"
    arq.write_text("\n".join(md), encoding="utf-8")
    print(f"Relatório: {arq}")
    for titulo, chave in secoes:
        print(f"  {titulo}: {len(rel[chave])}")
    return rel


if __name__ == "__main__":
    main()
