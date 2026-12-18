"""Ressincronização SOMENTE LEITURA (--dry-run padrão) entre config/historico.csv e o canal publicado no YouTube.

Resolve a pendência da rodada 2026-S51 (issue #6):
  1. Compara o estado real de cada vídeo no YouTube (público/privado/não listado, título atual, duração, comentários)
     com config/historico.csv (ex.: vídeos marcados como agendados localmente que já estão públicos).
  2. Audita o funil pós-upload nos vídeos recentes: 0 comentários do canal, lives quebradas (< 2 min) públicas,
     títulos duplicados de live e possíveis violações de B10.
  3. Só atualiza config/historico.csv se chamado explicitamente com --aplicar-csv (NUNCA escreve no YouTube).

Uso:
  .venv\\Scripts\\python.exe scripts\\sincronizar_canal.py                 (só relatório em relatorios/)
  .venv\\Scripts\\python.exe scripts\\sincronizar_canal.py --aplicar-csv   (atualiza privacidade_real/titulo no CSV local)
"""
import csv
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import textos as tx  # noqa: E402

PASTA = Path(__file__).resolve().parent.parent
HISTORICO = PASTA / "config" / "historico.csv"
RELATORIOS = PASTA / "relatorios"


def seg_iso(iso: str) -> int:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return ((d * 24 + h) * 60 + mi) * 60 + s


def buscar_remotos(limite: int = 50) -> list[dict]:
    from googleapiclient.discovery import build
    from auth_youtube import obter_credenciais
    import rede_ipv4  # noqa: F401

    yt = build("youtube", "v3", credentials=obter_credenciais(interativo=False))
    canal = yt.channels().list(part="contentDetails,snippet,statistics", mine=True).execute()["items"][0]
    uploads = canal["contentDetails"]["relatedPlaylists"]["uploads"]
    itens, token = [], None
    while len(itens) < limite:
        r = yt.playlistItems().list(part="contentDetails", playlistId=uploads,
                                    maxResults=min(50, limite - len(itens)), pageToken=token).execute()
        itens += r.get("items", [])
        token = r.get("nextPageToken")
        if not token:
            break
    ids = [i["contentDetails"]["videoId"] for i in itens]
    out = []
    for k in range(0, len(ids), 50):
        bloco = ids[k:k + 50]
        vr = yt.videos().list(part="snippet,status,contentDetails,statistics,liveStreamingDetails",
                              id=",".join(bloco)).execute()
        for v in vr.get("items", []):
            dur = seg_iso(v["contentDetails"].get("duration", ""))
            eh_live = "liveStreamingDetails" in v
            eh_short = (not eh_live) and 0 < dur <= 65
            out.append({
                "video_id": v["id"],
                "titulo": v["snippet"].get("title", ""),
                "descricao": v["snippet"].get("description", ""),
                "publicado_em": v["snippet"].get("publishedAt", "")[:16].replace("T", " "),
                "privacidade": v["status"].get("privacyStatus", "?"),
                "duracao_s": dur,
                "tipo": "live" if eh_live else ("short" if eh_short else "longo"),
                "views": int((v.get("statistics") or {}).get("viewCount", 0) or 0),
                "comentarios": int((v.get("statistics") or {}).get("commentCount", 0) or 0),
            })
    return out


def reconciliar(remotos: list[dict], linhas_csv: list[dict]) -> dict:
    por_id = {r["video_id"]: r for r in remotos}
    divergencias, alertas_funil = [], []
    vistos_titulos_live = {}
    for l in linhas_csv:
        vid = l.get("video_id", "")
        if vid and vid in por_id:
            r = por_id[vid]
            if l.get("privacidade_real") != r["privacidade"] or l.get("titulo") != r["titulo"]:
                divergencias.append({
                    "video_id": vid,
                    "csv_privacidade": l.get("privacidade_real"),
                    "yt_privacidade": r["privacidade"],
                    "csv_titulo": l.get("titulo"),
                    "yt_titulo": r["titulo"],
                })
    for r in remotos:
        if r["privacidade"] != "public":
            continue
        if r["tipo"] == "live":
            if 0 < r["duracao_s"] < 120:
                alertas_funil.append(f"LIVE CURTA/QUEBRADA PÚBLICA ({r['duracao_s']}s): {r['video_id']} — '{r['titulo']}' (sugestão: mudar p/ Não listado)")
            if r["titulo"] in vistos_titulos_live:
                alertas_funil.append(f"LIVE COM TÍTULO DUPLICADO: {r['video_id']} repete '{r['titulo']}' ({vistos_titulos_live[r['titulo']]})")
            vistos_titulos_live[r["titulo"]] = r["video_id"]
        else:
            if r["comentarios"] == 0:
                alertas_funil.append(f"SEM COMENTÁRIO FIXADO/PUBLICADO ({r['tipo']}): {r['video_id']} — '{r['titulo']}'")
            probs_b10 = tx.validar_titulo(r["titulo"], short=(r["tipo"] == "short"))
            if probs_b10:
                alertas_funil.append(f"ALERTA B10 ({r['tipo']} {r['video_id']}): {'; '.join(probs_b10)} — '{r['titulo']}'")
    ids_csv = {l.get("video_id") for l in linhas_csv if l.get("video_id")}
    fora_do_csv = [r for r in remotos if r["video_id"] not in ids_csv]
    return {"divergencias": divergencias, "fora_do_csv": fora_do_csv, "alertas_funil": alertas_funil}


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    aplicar = "--aplicar-csv" in argv
    linhas = []
    campos = ["data_upload", "projeto", "tipo", "ficheiro", "titulo", "video_id", "link", "modo",
              "publicar_lisboa", "privacidade_pedida", "privacidade_real", "estado"]
    if HISTORICO.exists():
        with HISTORICO.open(encoding="utf-8-sig", newline="") as f:
            rd = csv.DictReader(f)
            campos = rd.fieldnames or campos
            linhas = list(rd)
    remotos = buscar_remotos(60)
    res = reconciliar(remotos, linhas)
    RELATORIOS.mkdir(parents=True, exist_ok=True)
    arq = RELATORIOS / f"auditoria_canal_{datetime.now():%Y-%m-%d_%H%M}.md"
    md = [f"# Auditoria Canal × Histórico Local ({datetime.now():%d/%m/%Y %H:%M})",
          f"- Vídeos lidos na API: **{len(remotos)}** | Linhas no CSV local: **{len(linhas)}**",
          f"- Modo: **{'CSV LOCAL ATUALIZADO' if aplicar else 'SOMENTE LEITURA (--dry-run)'}** (zero escrita no YouTube)",
          "", "## 1. Divergências CSV local × YouTube", ""]
    for d in res["divergencias"] or [{"info": "Nenhuma divergência nas linhas existentes."}]:
        md.append(f"- `{d}`")
    md += ["", f"## 2. Publicados no canal ausentes de `historico.csv` ({len(res['fora_do_csv'])})", ""]
    for r in res["fora_do_csv"][:25]:
        md.append(f"- `{r['video_id']}` ({r['tipo']}, {r['privacidade']}, {r['views']} views) — {r['titulo']}")
    md += ["", f"## 3. Alertas de Funil, Lives e B10 ({len(res['alertas_funil'])})", ""]
    for a in res["alertas_funil"]:
        md.append(f"- {a}")
    arq.write_text("\n".join(md) + "\n", encoding="utf-8")
    if aplicar and HISTORICO.exists() and res["divergencias"]:
        por_id = {r["video_id"]: r for r in remotos}
        for l in linhas:
            r = por_id.get(l.get("video_id", ""))
            if r:
                l["privacidade_real"] = r["privacidade"]
                l["titulo"] = r["titulo"]
                l["estado"] = "sincronizado"
        with HISTORICO.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=campos)
            w.writeheader()
            w.writerows(linhas)
    print(f"Relatório salvo em: {arq}")
    print(f"Divergências: {len(res['divergencias'])} | Fora do CSV: {len(res['fora_do_csv'])} | Alertas funil/B10: {len(res['alertas_funil'])}")


if __name__ == "__main__":
    main()
