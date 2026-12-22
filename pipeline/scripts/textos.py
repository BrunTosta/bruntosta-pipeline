"""Títulos, descrições, tags e agenda de um ou mais projetos → saida\\LOTE_AAAA-MM-DD.md para aprovação.

Uso: .venv\\Scripts\\python.exe scripts\\textos.py <projeto> [<projeto> ...] [--inicio AAAA-MM-DD]

Regras (CLAUDE.md): títulos curtos e específicos, com número ou tempo; perguntas funcionam (dados da Fase 3);
nunca o KDA entre parênteses; português do Brasil; #Shorts nos Shorts; linguagem de jogador de LoL
(kill, triple kill, 107k de dano — nunca "abate").
Títulos escritos à mão em projeto.json ("titulo"/"titulo_alt" em cada short, "titulo_longo") têm prioridade.
Também grava saida\\lote_AAAA-MM-DD.json (lido pelo publicar_youtube.py) e o .txt de legenda de cada vídeo TikTok.
"""
import json
import re
import shutil
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent
TRABALHO = PASTA / "trabalho"
SAIDA = PASTA / "saida"

HORA_SHORTS = "21:00"   # (antes de 21/11) Lisboa = 18:00 Brasília — usado só com HORARIOS_TESTE = False
HORA_LONGO = "20:00"    # (antes de 21/11) Lisboa = 17:00 Brasília
# 21/11 (Bruno, horários de TESTE, não definitivos): Analytics = público BR mais ativo em dias úteis 18–22 h de Brasília.
# Ancorados em BRASÍLIA e convertidos para Lisboa (zoneinfo): no horário de verão europeu a hora de Lisboa sobe 1 h sozinha.
# Inverno em Lisboa: longo dia útil 22:00 · longo fim de semana 16:00 · Short 23:30.
HORARIOS_TESTE = True
BRT_LONGO_UTIL, BRT_LONGO_FDS, BRT_SHORT = "19:00", "13:00", "20:30"
# 18/12: também "(17 kills, 11 mortes)" (HkCArMjc9dQ saiu assim e fez 8 views)
KDA_PARENTESES = re.compile(r"\(\s*\d+\s*/\s*\d+\s*/\s*\d+[^)]*\)"
                            r"|\([^)]*\d+\s*(?:kills?|mortes?|deaths?|assist\w*|abates?)\b[^)]*\)", re.I)
# 18/12 (B10): spoiler do fim derruba o clique (-0vUwXhhkOQ "...e as duas terminaram em vitória" = 11 views)
SPOILERS = ("terminaram em vitória", "terminou em vitória", "perdi com quase", "fui promovido", "e venci",
            "e ganhei a partida", "e perdi a partida", "no final eu ganhei", "no final eu perdi")


def mmss(seg):
    seg = int(seg)
    return f"{seg // 3600}:{seg % 3600 // 60:02d}:{seg % 60:02d}" if seg >= 3600 else f"{seg // 60}:{seg % 60:02d}"


def frase(texto):
    """'ABATE TRIPLO\\nEM 9 SEGUNDOS' → 'Abate triplo em 9 segundos'."""
    t = " ".join(texto.split()).lower()
    t = re.sub(r"\b(adc|ace|kda|mvp|ff)\b", lambda m: m.group(1).upper(), t)  # siglas de LoL ficam em maiúsculas
    return t[:1].upper() + t[1:]


def validar_titulo(titulo, short):
    problemas = []
    if re.search(r"\babate|\bmil de dano", titulo, re.I):
        problemas.append("linguagem não-gamer ('abate'/'mil de dano' → kill / 107k de dano)")
    if KDA_PARENTESES.search(titulo):
        problemas.append("KDA entre parênteses (parece data)")
    if short and "#shorts" not in titulo.lower():
        problemas.append("falta #Shorts")
    if len(titulo) > 100:
        problemas.append("mais de 100 caracteres (limite do YouTube)")
    # 08/12 (Bruno): removida a trava "sem número nem pergunta". Ela viciava os títulos em placar ("Matei X 7 vezes")
    # e barrava títulos de opinião/curiosidade como os das referências ("O NOVO META DO MELHOR URGOT DO MUNDO!").
    return problemas


def _sem_acento(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def _radicais(t):
    """Radical de 5 letras de cada palavra com 4+ letras ('CLIPA' e 'clipar' viram 'clipa')."""
    return {w[:5] for w in re.findall(r"[a-z]{4,}", _sem_acento(t))}


def validar_embalagem_b10(titulo, capa_texto="", descricao="", tipo="longo"):
    """18/12 (B10 blindado): devolve a lista de problemas da embalagem; vazia = passa.
    Longo: IA no título, sem spoiler, sem placar entre parênteses, capa até 3 palavras sem repetir o título,
    pergunta nas 2 primeiras linhas da descrição e nada de "ativa o sininho"."""
    p = []
    if KDA_PARENTESES.search(titulo or ""):
        p.append("placar entre parênteses no título")
    baixo = _sem_acento(titulo or "")
    for s in SPOILERS:
        if _sem_acento(s) in baixo:
            p.append(f"spoiler do fim no título ('{s}')")
    if tipo == "longo" and not re.search(r"\bIA\b", titulo or ""):
        p.append("título de longo sem a IA (B10: [IA] + conflito + risco)")
    if capa_texto:
        palavras = re.findall(r"[\wÀ-ÿ'!?]+", capa_texto)
        palavras = [w for w in palavras if re.search(r"\w", w)]
        if len(palavras) > 3:
            p.append(f"capa com {len(palavras)} palavras (máximo 3)")
        rep = _radicais(capa_texto) & _radicais(titulo or "")
        if rep:
            p.append(f"capa repete palavra do título ({', '.join(sorted(rep))})")
    if descricao:
        if "sininho" in descricao.lower():
            p.append("descrição com 'ativa o sininho' (B6)")
        if tipo == "longo" and not any("?" in l for l in [l for l in descricao.splitlines() if l.strip()][:2]):
            p.append("descrição sem pergunta de sim ou não nas 2 primeiras linhas")
    return p


def tags_base(proj):
    camp = proj["campeao"]
    tags = ["League of Legends", "LoL", camp, f"{camp} {proj['funcao']}", proj["funcao"], "SoloQ", "EUW",
            "LoL Brasil", "melhores jogadas LoL", "bruntosta"]
    if proj.get("elo"):
        tags.append(proj["elo"].split()[0])
    if camp.lower() == "veigar" and proj["funcao"] == "ADC":
        tags += ["Veigar ADC", "Veigar bot", "build diferente"]
    elif camp.lower() == "veigar" and proj["funcao"] == "MID":
        tags += ["Veigar mid", "Veigar build", "mid lane"]
    return tags


def hashtags(proj, short):
    camp = re.sub(r"\W", "", proj["campeao"])
    return f"#LeagueOfLegends #LoL #{camp}" + (" #Shorts" if short else "")


def chamada(proj):
    return "ADC fora da meta" if proj["funcao"] == "ADC" else f"{proj['campeao']} e picks fora da meta"


def textos_short(v, proj, k):
    manual = (proj.get("shorts_manuais") or [{}] * k)[k - 1] if k <= len(proj.get("shorts_manuais", [])) else {}
    base = re.sub(rf"\b{re.escape(proj['campeao'].lower())}\b", proj["campeao"], frase(v["texto_topo"]).rstrip(".!?"))
    titulo = manual.get("titulo") or f"{base} de {proj['campeao']} 😱 #Shorts"
    alt = manual.get("titulo_alt") or f"Você teria feito essa jogada? {proj['campeao']} {proj['funcao']} #Shorts"
    contexto = " · ".join(x for x in [f"{proj['campeao']} {proj['funcao']}", proj.get("elo"), "EUW"] if x)
    abertura = manual.get("descricao") or base + ("?" if v["texto_topo"].rstrip().endswith("?") else ".")
    descricao = (f"{abertura}\n\n🎮 {contexto}\n"
                 f"▶️ Os melhores momentos dessa partida: {{LINK_LONGO}}\n\n"
                 f"🔔 Se inscreve pra acompanhar: {chamada(proj)} toda semana.\n\n{hashtags(proj, True)}")
    tags = tags_base(proj) + [re.sub(r"[^\w\s]", "", base.lower()).strip(), "shorts"]
    return titulo, alt, descricao, tags


def textos_longo(v, proj):
    titulo = proj.get("titulo_longo") or f"{frase(proj.get('gancho') or proj['campeao'])} | {proj['campeao']} {proj['funcao']}"
    alt = proj.get("titulo_longo_alt") or ""
    caps = "\n".join(f"{mmss(c['t'])} {c['nome']}" for c in v.get("capitulos", []))
    contexto = " · ".join(x for x in [f"{proj['campeao']} {proj['funcao']}", proj.get("elo"), "EUW",
                                      f"KDA final {proj['kda_final']}" if proj.get("kda_final") else "",
                                      proj.get("resultado")] if x)
    serie = f"📺 Série: {proj['serie']}" + (f" — episódio {proj['episodio']}" if proj.get("episodio") else "") + "\n" \
        if proj.get("serie") else ""
    completa = f"🎥 Partida completa: {proj['partida_completa']}\n" if proj.get("partida_completa") else ""
    abertura = proj.get("descricao_longo") or frase(proj.get("promessa") or proj.get("gancho") or "")
    pergunta = proj.get("pergunta_descricao") or ""   # 18/12 (B10): pergunta de sim ou não nas 2 primeiras linhas
    topo = f"{abertura}\n{pergunta}" if pergunta else abertura
    descricao = (f"{topo}\n\n🎮 {contexto}\n{serie}{completa}\n"
                 f"⏱️ Capítulos\n{caps}\n\n"
                 f"🔔 Se inscreve: toda semana tem {chamada(proj)} no EUW.\n\n{hashtags(proj, False)}")
    return titulo, alt, descricao, tags_base(proj)


def brt_para_lisboa(dia, hhmm):
    from zoneinfo import ZoneInfo
    x = datetime.fromisoformat(f"{dia.isoformat()} {hhmm}").replace(tzinfo=ZoneInfo("America/Sao_Paulo"))
    return x.astimezone(ZoneInfo("Europe/Lisbon")).strftime("%Y-%m-%d %H:%M")


def agenda(n_shorts, inicio):
    """Longo no 1.º dia (os Shorts levam a ele), depois um Short por dia. Datas/horas em Lisboa."""
    dias = [inicio + timedelta(days=k) for k in range(n_shorts + 1)]
    if not HORARIOS_TESTE:
        return ([f"{dias[0].isoformat()} {HORA_LONGO}"], [f"{d.isoformat()} {HORA_SHORTS}" for d in dias[1:]])
    longo = brt_para_lisboa(dias[0], BRT_LONGO_FDS if dias[0].weekday() >= 5 else BRT_LONGO_UTIL)
    return [longo], [brt_para_lisboa(d, BRT_SHORT) for d in dias[1:]]


def ja_publicados():
    """Ficheiros já enviados (config\\historico.csv) — não voltam a entrar num lote."""
    historico = PASTA / "config" / "historico.csv"
    if not historico.exists():
        return set()
    import csv
    with historico.open(encoding="utf-8-sig", newline="") as f:
        return {l["ficheiro"] for l in csv.DictReader(f) if l.get("video_id")}


def gravacoes_para_arquivar():
    """Regra do Bruno (02/11): gravação (e a CAM_) com todos os vídeos já públicos → arquivo do Google Drive."""
    historico = PASTA / "config" / "historico.csv"
    if not historico.exists():
        return []
    import csv
    with historico.open(encoding="utf-8-sig", newline="") as f:
        linhas = list(csv.DictReader(f))
    lista = []
    for pasta in TRABALHO.iterdir():
        m, e = pasta / "momentos.json", pasta / "edicao.json"
        if not (m.exists() and e.exists()):
            continue
        gravacao = Path(json.loads(m.read_text(encoding="utf-8"))["gravacao"])
        videos = json.loads(e.read_text(encoding="utf-8"))["videos"]
        enviados = {l["ficheiro"]: l for l in linhas if l["projeto"] == pasta.name and l.get("video_id")}
        if not gravacao.exists() or not videos or any(v["ficheiro"] not in enviados for v in videos):
            continue
        # agendados: contam a partir da hora de publicação (publicar_lisboa); imediatos: da hora do upload
        ultimo = max(datetime.strptime(enviados[v["ficheiro"]].get("publicar_lisboa") or
                                       enviados[v["ficheiro"]]["data_upload"], "%Y-%m-%d %H:%M") for v in videos)
        if datetime.now() >= ultimo:
            cams = list(gravacao.parent.glob(f"CAM_{gravacao.stem.replace(' ', '_')}*.mp4"))
            for g in [gravacao] + cams:
                lista.append({"ficheiro": str(g), "gb": round(g.stat().st_size / 1024**3, 2),
                              "motivo": f"todos os vídeos públicos; último a {ultimo:%Y-%m-%d %H:%M}"})
    return lista


def main(projetos, inicio):
    hoje = date.today().isoformat()
    itens = []
    for projeto in projetos:
        pasta = TRABALHO / projeto
        edicao = json.loads((pasta / "edicao.json").read_text(encoding="utf-8"))
        proj = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
        publicados = ja_publicados()
        videos = [v for v in edicao["videos"] if v["ficheiro"] not in publicados]
        longos = [v for v in videos if v["tipo"] == "longo"]
        shorts = [v for v in videos if v["tipo"] == "short"]
        datas_longo, datas_shorts = agenda(len(shorts), inicio)
        inicio += timedelta(days=len(shorts) + 1)
        for v in longos:
            t, alt, d, tg = textos_longo(v, proj)
            itens.append({"projeto": projeto, "tipo": "longo", "ficheiro": v["ficheiro"], "thumbnail": v.get("thumbnail"),
                          "titulo": t, "titulo_alt": alt, "descricao": d, "tags": tg, "publicar": datas_longo[0],
                          "modo": "agendar", "duracao": mmss(v["duracao_s"]),
                          "avisos": validar_titulo(t, False) + v.get("avisos_gancho", [])
                          + validar_embalagem_b10(t, proj.get("capa_texto", ""), d, "longo")})
        for v in shorts:
            # posição do Short em projeto.json (para os títulos manuais), pelo nome do ficheiro ..._shortN.mp4
            k = int(re.search(r"_short(\d+)\.mp4$", v["ficheiro"]).group(1))
            t, alt, d, tg = textos_short(v, proj, k)
            item = {"projeto": projeto, "tipo": "short", "ficheiro": v["ficheiro"], "thumbnail": None,
                    "variante": v.get("variante", "A"),
                    "titulo": t, "titulo_alt": alt, "descricao": d, "tags": tg,
                    "publicar": datas_shorts[shorts.index(v)],
                    "modo": "agendar", "duracao": mmss(v["duracao_s"]), "nota": v.get("nota", ""),
                    "tiktok": v.get("tiktok"), "avisos": validar_titulo(t, True)}
            itens.append(item)
        # legenda do TikTok para TODOS os Shorts (também os já publicados no YouTube): título sem #Shorts + hashtags
        for v in edicao["videos"]:
            if v["tipo"] == "short" and v.get("tiktok"):
                k = int(re.search(r"_short(\d+)\.mp4$", v["ficheiro"]).group(1))
                t = textos_short(v, proj, k)[0]
                camp = re.sub(r"\W", "", proj["campeao"]).lower()  # hashtags de nicho > #fyp genérico
                legenda = t.replace("#Shorts", "").strip() + f" #{camp} #leagueoflegends #lolbrasil #lolclips"
                (PASTA / v["tiktok"]["ficheiro"]).with_suffix(".txt").write_text(legenda, encoding="utf-8")
                # pasta de postagem rápida (pedido de 04/11): ficheiro com o título no nome + legenda ao lado,
                # para o Bruno postar do telemóvel (TikTok/Instagram) sem procurar qual é qual
                pronto = SAIDA / "uploads" / projeto
                pronto.mkdir(parents=True, exist_ok=True)
                nome = re.sub(r'[\\/:*?"<>|#]', "", t.replace("#Shorts", "")).strip()[:80]
                shutil.copy(PASTA / v["tiktok"]["ficheiro"], pronto / f"{k} - {nome}.mp4")
                (pronto / f"{k} - {nome}.txt").write_text(legenda, encoding="utf-8")

    arquivar = gravacoes_para_arquivar()
    sufixo, n = "", 1
    while (SAIDA / f"lote_{hoje}{sufixo}.json").exists():  # nunca sobrescrever um lote anterior do mesmo dia
        n += 1
        sufixo = f"_{n}"
    hoje_nome = f"{hoje}{sufixo}"
    (SAIDA / f"lote_{hoje_nome}.json").write_text(json.dumps({"data": hoje, "aprovado": False, "itens": itens,
                                                         "arquivar": arquivar}, ensure_ascii=False, indent=1),
                                             encoding="utf-8")
    md = [f"# LOTE {hoje} — para aprovar",
          "Responde \"aprovado\" no chat para publicar (ou diz o que mudar). Horas em hora de Lisboa "
          "(Lisboa 21:00 = Brasília 18:00).\n",
          "| # | Tipo | Ficheiro | Duração | Título | Publicar | Modo |", "|---|---|---|---|---|---|---|"]
    for n, it in enumerate(itens, 1):
        md.append(f"| {n} | {it['tipo']} | `{Path(it['ficheiro']).name}` | {it['duracao']} | {it['titulo'].replace('|', chr(92) + '|')} | "
                  f"{it['publicar']} | {it['modo']} |")
    for n, it in enumerate(itens, 1):
        md += [f"\n## {n}. {it['tipo'].upper()} — {Path(it['ficheiro']).name}",
               f"**Título:** {it['titulo']}"]
        if it.get("titulo_alt"):
            md.append(f"**Alternativa:** {it['titulo_alt']}")
        if it.get("nota"):
            md.append(f"**Jogada:** {it['nota']}")
        if it.get("variante"):
            md.append(f"**Variante (experiências):** {it['variante']}")
        if it.get("thumbnail"):
            md.append(f"**Thumbnail:** `{it['thumbnail']}`")
        if it.get("tiktok"):
            md.append(f"**TikTok:** `{it['tiktok']['ficheiro']}` ({it['tiktok']['mb']} MB) + capa + .txt")
        md += [f"**Publicar:** {it['publicar']} ({it['modo']})", f"**Tags:** {', '.join(it['tags'])}",
               "**Descrição:**", "```", it["descricao"], "```"]
        if it["avisos"]:
            md.append("⚠️ " + "; ".join(it["avisos"]))
    md.append("\n## Gravações para arquivar (vão para o Google Drive, bruntosta-arquivo, quando aprovares)")
    if arquivar:
        md += [f"- `{a['ficheiro']}` — {a['gb']} GB ({a['motivo']})" for a in arquivar]
        md.append(f"\nTotal: {sum(a['gb'] for a in arquivar):.1f} GB")
    else:
        md.append("Nenhuma (só entram gravações com todos os vídeos já públicos).")
    destino = SAIDA / f"LOTE_{hoje_nome}.md"
    destino.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Lote: {destino}")
    return itens


if __name__ == "__main__":
    args = sys.argv[1:]
    inicio = date.today() + timedelta(days=1)
    if "--inicio" in args:
        i = args.index("--inicio")
        inicio = datetime.strptime(args[i + 1], "%Y-%m-%d").date()
        args = args[:i] + args[i + 2:]
    main(args, inicio)
