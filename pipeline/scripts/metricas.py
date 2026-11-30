"""Métricas do canal (YouTube Analytics API).

Uso: .venv\\Scripts\\python.exe scripts\\metricas.py [dias]   (por omissão 90)

Para cada vídeo publicado nos últimos N dias puxa: visualizações, tempo de exibição,
percentagem média visualizada, inscritos ganhos e a curva de retenção (audienceWatchRatio).
Gera relatorios\\metricas_AAAA-MM-DD.md (+ .json com os dados brutos) e atualiza a
linha da semana em config\\metas.md.
"""
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

from googleapiclient.discovery import build

from auth_youtube import obter_credenciais
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rede_ipv4  # noqa: E402,F401  (21/11: IPv6 pendurado nesta rede)

PASTA = Path(__file__).resolve().parent.parent
RELATORIOS = PASTA / "relatorios"
METAS = PASTA / "config" / "metas.md"
LIMITE_SHORT = 180  # segundos; acima disto conta como vídeo longo


def segundos(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    d, h, mi, s = (int(x or 0) for x in m.groups()) if m else (0, 0, 0, 0)
    return ((d * 24 + h) * 60 + mi) * 60 + s


def mmss(seg):
    seg = int(round(seg))
    return f"{seg // 60}:{seg % 60:02d}"


# ---------------------------------------------------------------- recolha

def videos_do_canal(yt, desde):
    canal = yt.channels().list(part="contentDetails,statistics", mine=True).execute()["items"][0]
    uploads = canal["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, pagina = [], None
    while True:
        r = yt.playlistItems().list(part="contentDetails", playlistId=uploads,
                                    maxResults=50, pageToken=pagina).execute()
        for it in r["items"]:
            if it["contentDetails"].get("videoPublishedAt", "")[:10] >= desde.isoformat():
                ids.append(it["contentDetails"]["videoId"])
        pagina = r.get("nextPageToken")
        if not pagina:
            break
    videos = []
    for i in range(0, len(ids), 50):
        r = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50])).execute()
        for v in r["items"]:
            dur = segundos(v["contentDetails"]["duration"])
            videos.append({
                "id": v["id"],
                "titulo": v["snippet"]["title"],
                "publicado": v["snippet"]["publishedAt"][:10],
                "duracao_s": dur,
                "tipo": "Short" if dur <= LIMITE_SHORT else "Longo",
                "gostos": int(v["statistics"].get("likeCount", 0)),
                "views_total": int(v["statistics"].get("viewCount", 0)),  # atual; a Analytics tem atraso
            })
    return videos, int(canal["statistics"].get("subscriberCount", 0))


def metricas_por_video(ya, inicio, fim):
    r = ya.reports().query(
        ids="channel==MINE", startDate=inicio.isoformat(), endDate=fim.isoformat(),
        metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained",
        dimensions="video", sort="-views", maxResults=200,
    ).execute()
    cols = [c["name"] for c in r["columnHeaders"]]
    return {linha[0]: dict(zip(cols[1:], linha[1:])) for linha in r.get("rows", [])}


def retencao(ya, video_id, inicio, fim):
    r = ya.reports().query(
        ids="channel==MINE", startDate=inicio.isoformat(), endDate=fim.isoformat(),
        metrics="audienceWatchRatio,relativeRetentionPerformance",
        dimensions="elapsedVideoTimeRatio", filters=f"video=={video_id}", sort="elapsedVideoTimeRatio",
    ).execute()
    return [{"pos": l[0], "ratio": l[1], "relativa": l[2]} for l in r.get("rows", [])]


def horas_longos_12_meses(ya, videos_longos_ids, fim):
    """Horas de exibição dos vídeos longos nos últimos 365 dias (a métrica do Programa de Parcerias)."""
    if not videos_longos_ids:
        return 0.0
    r = ya.reports().query(
        ids="channel==MINE", startDate=(fim - timedelta(days=365)).isoformat(), endDate=fim.isoformat(),
        metrics="estimatedMinutesWatched", filters="video==" + ",".join(videos_longos_ids[:200]),
    ).execute()
    linhas = r.get("rows") or [[0]]
    return linhas[0][0] / 60


# ---------------------------------------------------------------- análise

def resumo_retencao(curva, dur):
    """Pontos-chave da curva: início, onde cai abaixo de 50 %, maior queda e fim."""
    if not curva:
        return None
    ratios = [p["ratio"] for p in curva]
    abaixo_50 = next((p["pos"] for p in curva if p["ratio"] < 0.5), None)
    # maior queda entre pontos consecutivos (ignora o primeiro ponto, que é ruído do arranque)
    quedas = [(ratios[i - 1] - ratios[i], curva[i]["pos"]) for i in range(2, len(curva))]
    queda, pos_queda = max(quedas) if quedas else (0, 0)
    return {
        "inicio": ratios[0],
        "meio": ratios[len(ratios) // 2],
        "fim": ratios[-1],
        "abaixo_50_s": abaixo_50 * dur if abaixo_50 is not None else None,
        "maior_queda_pts": queda,
        "maior_queda_s": pos_queda * dur,
        "relativa_media": sum(p["relativa"] for p in curva) / len(curva),
    }


CARACTERISTICAS = {
    "tem número": lambda t: bool(re.search(r"\d", t)),
    "tem tempo (seg/min)": lambda t: bool(re.search(r"\d+\s*(segundo|minuto|seg|min|s\b)", t, re.I)),
    "fala de abates (kill/abate)": lambda t: bool(re.search(r"kill|abate|ace", t, re.I)),
    "palavra em MAIÚSCULAS": lambda t: bool(re.search(r"\b[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{4,}\b", t.replace("VEIGAR", "").replace("ADC", ""))),
    "até 45 caracteres (sem #Shorts)": lambda t: len(t.replace("#Shorts", "").strip()) <= 45,
    "pergunta (?)": lambda t: "?" in t,
    "parênteses": lambda t: "(" in t,
}


def media(xs):
    return sum(xs) / len(xs) if xs else 0


def analise_titulos(videos):
    linhas = []
    for nome, teste in CARACTERISTICAS.items():
        com = [v["views_total"] for v in videos if teste(v["titulo"])]
        sem = [v["views_total"] for v in videos if not teste(v["titulo"])]
        linhas.append((nome, len(com), media(com), len(sem), media(sem)))
    return linhas


def conclusoes(shorts, longos):
    out = []
    curtos = [v for v in shorts if v["duracao_s"] <= 30]
    compridos = [v for v in shorts if v["duracao_s"] > 30]
    if curtos and compridos:
        out.append(f"- Shorts até 30 s: média de {media([v['views_total'] for v in curtos]):.0f} views e "
                   f"{media([v['pct_media'] for v in curtos]):.0f} % visto. Shorts com mais de 30 s: "
                   f"{media([v['views_total'] for v in compridos]):.0f} views e "
                   f"{media([v['pct_media'] for v in compridos]):.0f} % visto.")
    pontos = sorted(v["retencao"]["abaixo_50_s"] for v in shorts
                    if v["retencao"] and v["retencao"]["abaixo_50_s"] is not None)
    if pontos:
        out.append(f"- Nos Shorts, metade do público já saiu, em mediana, aos **{mmss(pontos[len(pontos) // 2])}**. "
                   "O lance principal tem de acontecer antes disso.")
    if shorts:
        m = max(shorts, key=lambda v: v["pct_media"])
        out.append(f"- Short que melhor segurou: \"{m['titulo']}\" ({m['pct_media']:.0f} % visto, {m['duracao_s']} s).")
    com_horas = sorted(longos, key=lambda v: -v["minutos"])
    if com_horas and com_horas[0]["minutos"] > 0:
        m = com_horas[0]
        out.append(f"- Vídeo longo que mais horas deu: \"{m['titulo']}\" — {m['minutos'] / 60:.1f} h, "
                   f"{m['pct_media']:.0f} % visto em média.")
    return out


# ---------------------------------------------------------------- relatório

def gerar_relatorio(videos, inscritos, horas_longos, inicio, fim):
    shorts = sorted([v for v in videos if v["tipo"] == "Short"], key=lambda v: -v["pct_media"])
    longos = [v for v in videos if v["tipo"] == "Longo"]
    total_views = sum(v["views"] for v in videos)
    out = [f"# Métricas do canal — {fim.isoformat()}",
           f"Período: {inicio.isoformat()} a {fim.isoformat()} (vídeos publicados neste período). "
           "Os dados da YouTube Analytics têm 2–3 dias de atraso.\n",
           "## Resumo",
           f"- Inscritos: **{inscritos}**",
           f"- Vídeos analisados: {len(videos)} ({len(shorts)} Shorts, {len(longos)} longos), {total_views} visualizações no total",
           f"- Inscritos ganhos no período: {sum(v['inscritos'] for v in videos)}",
           f"- Horas em vídeos longos, últimos 12 meses: **{horas_longos:.1f} h** de 4.000 h "
           f"({horas_longos / 40:.2f} %)\n",
           "## Conclusões"] + conclusoes(shorts, longos) + [
           "\n## Todos os vídeos",
           "| Tipo | Data | Duração | Views (hoje) | Min. vistos | Duração média vista | % média vista | Inscritos | Título |",
           "|---|---|---|---|---|---|---|---|---|"]
    for v in sorted(videos, key=lambda v: v["publicado"], reverse=True):
        out.append(f"| {v['tipo']} | {v['publicado']} | {mmss(v['duracao_s'])} | {v['views_total']} | "
                   f"{v['minutos']:.0f} | {mmss(v['media_s'])} | {v['pct_media']:.0f} % | {v['inscritos']} | {v['titulo']} |")

    out += ["\n## Shorts que seguraram melhor o público",
            "Ordenados pela percentagem média visualizada (acima de 100 % = as pessoas viram mais de uma vez).\n",
            "| # | % média vista | Duração | Views | Título |", "|---|---|---|---|---|"]
    for i, v in enumerate(shorts, 1):
        out.append(f"| {i} | {v['pct_media']:.0f} % | {v['duracao_s']} s | {v['views']} | {v['titulo']} |")

    out += ["\n## Onde as pessoas saem",
            "Retenção = percentagem do público que ainda está a ver naquele ponto do vídeo. "
            "'Vs. semelhantes' compara com vídeos do mesmo tamanho no YouTube (0,5 = na média).\n",
            "| Vídeo | Início | Meio | Fim | Cai abaixo de 50 % em | Maior queda | Vs. semelhantes |",
            "|---|---|---|---|---|---|---|"]
    sem_dados = 0
    for v in sorted(videos, key=lambda v: -v["views_total"]):
        r = v["retencao"]
        if not r:
            sem_dados += 1
            continue
        abaixo = mmss(r["abaixo_50_s"]) if r["abaixo_50_s"] is not None else "nunca"
        out.append(f"| {v['titulo'][:50]} | {r['inicio']:.0%} | {r['meio']:.0%} | {r['fim']:.0%} | {abaixo} | "
                   f"{mmss(r['maior_queda_s'])} (−{r['maior_queda_pts']:.0%}) | {r['relativa_media']:.2f} |")
    if sem_dados:
        out.append(f"\n{sem_dados} vídeos sem curva de retenção (o YouTube só a dá com visualizações suficientes).")

    out += ["\n## O que os títulos com mais visualizações têm em comum",
            "Média de visualizações dos títulos que têm cada característica vs. os que não têm. "
            "Amostra pequena: serve de pista, não de prova.\n",
            "| Característica | Nº com | Média views (com) | Nº sem | Média views (sem) |", "|---|---|---|---|---|"]
    # Shorts com menos de 10 views quase nunca chegaram a ser distribuídos; só baralham a comparação
    for nome, nc, mc, ns, ms in analise_titulos([v for v in shorts if v["views_total"] >= 10] or videos):
        out.append(f"| {nome} | {nc} | {mc:.0f} | {ns} | {ms:.0f} |")

    top = sorted(videos, key=lambda v: -v["views_total"])[:5]
    out += ["\nTop 5 por visualizações:"] + [f"- {v['views_total']} views — {v['titulo']}" for v in top]
    return "\n".join(out) + "\n"


def atualizar_metas(inscritos, horas_longos, videos, fim):
    if not METAS.exists():
        return
    semana = f"{fim.isocalendar().year}-S{fim.isocalendar().week:02d}"
    texto = METAS.read_text(encoding="utf-8")
    linhas = texto.rstrip("\n").split("\n")
    anteriores = [l for l in linhas if l.startswith("| 20") and not l.startswith(f"| {semana} ")]
    ins_ant = int(anteriores[-1].split("|")[2]) if anteriores else inscritos
    h_ant = float(anteriores[-1].split("|")[4]) if anteriores else horas_longos
    sete = (fim - timedelta(days=7)).isoformat()
    n_longos = sum(1 for v in videos if v["tipo"] == "Longo" and v["publicado"] > sete)
    n_shorts = sum(1 for v in videos if v["tipo"] == "Short" and v["publicado"] > sete)
    nova = (f"| {semana} | {inscritos} | {inscritos - ins_ant:+d} | {horas_longos:.1f} | {horas_longos - h_ant:+.1f} | "
            f"{n_longos} | {n_shorts} | atualizado {fim.isoformat()} |")
    linhas = [l for l in linhas if not l.startswith(f"| {semana} ")] + [nova]
    METAS.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def main(dias=90):
    creds = obter_credenciais()
    yt = build("youtube", "v3", credentials=creds)
    ya = build("youtubeAnalytics", "v2", credentials=creds)
    fim = date.today()
    inicio = fim - timedelta(days=dias)

    videos, inscritos = videos_do_canal(yt, inicio)
    stats = metricas_por_video(ya, inicio, fim)
    for v in videos:
        s = stats.get(v["id"], {})
        v.update(views=int(s.get("views", 0)), minutos=float(s.get("estimatedMinutesWatched", 0)),
                 media_s=float(s.get("averageViewDuration", 0)), pct_media=float(s.get("averageViewPercentage", 0)),
                 inscritos=int(s.get("subscribersGained", 0)))
        v["curva"] = retencao(ya, v["id"], inicio, fim)
        v["retencao"] = resumo_retencao(v["curva"], v["duracao_s"])

    # horas dos longos: inclui longos mais antigos que o período, por isso consulta todos os do último ano
    longos_ano, _ = videos_do_canal(yt, fim - timedelta(days=365))
    horas_longos = horas_longos_12_meses(ya, [v["id"] for v in longos_ano if v["tipo"] == "Longo"], fim)

    RELATORIOS.mkdir(exist_ok=True)
    md = RELATORIOS / f"metricas_{fim.isoformat()}.md"
    md.write_text(gerar_relatorio(videos, inscritos, horas_longos, inicio, fim), encoding="utf-8")
    (RELATORIOS / f"metricas_{fim.isoformat()}.json").write_text(
        json.dumps({"inscritos": inscritos, "horas_longos_12m": horas_longos, "videos": videos},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    atualizar_metas(inscritos, horas_longos, videos, fim)
    print(f"Relatório: {md}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 90)
