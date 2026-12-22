"""Publica no YouTube um LOTE aprovado (upload resumível pela API oficial).

Uso:
  .venv\\Scripts\\python.exe scripts\\publicar_youtube.py --simular       (verifica tudo, não envia nada)
  .venv\\Scripts\\python.exe scripts\\publicar_youtube.py                  (envia o lote mais recente)
  .venv\\Scripts\\python.exe scripts\\publicar_youtube.py saida\\lote_2026-10-30.json

Regras (CLAUDE.md):
  - Só envia lotes com "aprovado": true (marcado depois de o Bruno escrever "aprovado" no chat).
  - Vídeo longo primeiro; o link dele substitui {LINK_LONGO} nas descrições dos Shorts.
  - Categoria Jogos (20). Modo "agendar" = private + publishAt; "imediato" = public; "privado" = private.
  - Depois do upload confirma o vídeo na API, regista em config\\historico.csv e apaga o ficheiro final de saida\\.
  - Nunca apaga a gravação original. Os ficheiros do TikTok ficam em saida\\tiktok\\.
"""
import csv
import json
import random
import shutil
import socket
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

from auth_youtube import obter_credenciais
from organizar_canal import adicionar, playlists_para
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rede_ipv4  # noqa: E402,F401  (21/11: IPv6 pendurado nesta rede)

PASTA = Path(__file__).resolve().parent.parent
SAIDA = PASTA / "saida"
HISTORICO = PASTA / "config" / "historico.csv"
LISBOA = ZoneInfo("Europe/Lisbon")
CATEGORIA_JOGOS = "20"
COLUNAS = ["data_upload", "projeto", "tipo", "ficheiro", "titulo", "video_id", "link", "modo",
           "publicar_lisboa", "privacidade_pedida", "privacidade_real", "estado"]
ERROS_TEMPORARIOS = {500, 502, 503, 504}


# ---------------------------------------------------------------- lote e validação

def lote_mais_recente():
    lotes = sorted(SAIDA.glob("lote_*.json"))
    if not lotes:
        raise SystemExit("Não há nenhum lote em saida\\ (corre primeiro o textos.py).")
    return lotes[-1]


def para_utc(texto_lisboa):
    local = datetime.strptime(texto_lisboa, "%Y-%m-%d %H:%M").replace(tzinfo=LISBOA)
    return local.astimezone(timezone.utc)


def ja_enviados():
    if not HISTORICO.exists():
        return {}
    with HISTORICO.open(encoding="utf-8-sig", newline="") as f:
        return {l["ficheiro"]: l for l in csv.DictReader(f) if l.get("video_id")}


def validar(lote):
    """Lista de problemas que impedem o envio (vazia = tudo certo)."""
    problemas, agora = [], datetime.now(timezone.utc)
    enviados = ja_enviados()
    for n, it in enumerate(lote["itens"], 1):
        nome = f"#{n} {Path(it['ficheiro']).name}"
        if it["ficheiro"] in enviados:
            continue  # já enviado antes: vai ser saltado
        if not (PASTA / it["ficheiro"]).exists():
            problemas.append(f"{nome}: ficheiro não existe")
        if len(it["titulo"]) > 100:
            problemas.append(f"{nome}: título com mais de 100 caracteres")
        if "<" in it["titulo"] or ">" in it["titulo"]:
            problemas.append(f"{nome}: o YouTube não aceita < ou > no título")
        if len(it["descricao"]) > 5000:
            problemas.append(f"{nome}: descrição com mais de 5000 caracteres")
        if sum(len(t) + 1 for t in it["tags"]) > 500:
            problemas.append(f"{nome}: tags com mais de 500 caracteres no total")
        if it["modo"] not in ("agendar", "imediato", "privado"):
            problemas.append(f"{nome}: modo '{it['modo']}' desconhecido")
        if it["modo"] == "agendar" and para_utc(it["publicar"]) <= agora:
            problemas.append(f"{nome}: data de publicação {it['publicar']} já passou")
        if it.get("thumbnail") and not (PASTA / it["thumbnail"]).exists():
            problemas.append(f"{nome}: thumbnail não existe")
    return problemas


DATA_B10 = "2026-12-18"


def faltas_b10(lote):
    """18/12: fecha a brecha do faltas_equipe(). Lote novo só sobe com produção completa, tecnica.json aprovado
    (1080p60, eco, capa não-preta), tratamento.json sem item pendente/bloqueia e embalagem B10 sem problema."""
    if str(lote.get("data", "")) < DATA_B10:
        return []
    import producao
    import textos
    faltas = []
    try:
        producao.exigir_para_lote(lote)
    except RuntimeError as e:
        faltas.append(str(e))
    est = PASTA / "trabalho" / "estudio"
    enviados = ja_enviados()
    for it in lote.get("itens", []):
        if it.get("ficheiro") in enviados:
            continue
        nome = Path(it.get("ficheiro", "")).stem
        tec = est / nome / "tecnica.json"
        if not tec.exists():
            faltas.append(f"{nome}: falta tecnica.json (scripts/checagem_tecnica.py medir + visual)")
        else:
            t = json.loads(tec.read_text(encoding="utf-8"))
            crit = t.get("criterios", {})
            if not t.get("aprovado_tecnico"):
                faltas.append(f"{nome}: técnica não aprovada")
            for chave in ("fps >= 59", "resolução >= 1920x1080 / 1080x1920"):
                if not crit.get(chave):
                    faltas.append(f"{nome}: técnica reprovou '{chave}'")
            for prefixo in ("eco <=", "primeiro quadro visível"):
                ok = [v for k, v in crit.items() if k.startswith(prefixo)]
                if not ok:
                    faltas.append(f"{nome}: tecnica.json antigo, sem '{prefixo}' (medir de novo)")
                elif not all(ok):
                    faltas.append(f"{nome}: técnica reprovou '{prefixo}'")
        trat = est / nome / "tratamento.json"
        if trat.exists():
            ruins = [i for i in json.loads(trat.read_text(encoding="utf-8")).get("itens", [])
                     if i.get("decisao") in ("pendente", "bloqueia")]
            if ruins:
                faltas.append(f"{nome}: {len(ruins)} item(ns) pendente/bloqueia no tratamento.json")
        else:
            faltas.append(f"{nome}: falta tratamento.json")
        for p in textos.validar_embalagem_b10(it.get("titulo", ""), it.get("capa_texto", ""), it.get("descricao", ""),
                                              it.get("tipo", "longo")):
            faltas.append(f"{nome}: B10 — {p}")
    return faltas


# ---------------------------------------------------------------- envio

def corpo(it, descricao):
    status = {"selfDeclaredMadeForKids": False, "embeddable": True}
    if it.get("ia"):  # 16/11: vozes de IA (Rita e Gomes) → selo "conteúdo alterado ou sintético" do YouTube
        status["containsSyntheticMedia"] = True
    if it["modo"] == "imediato":
        status["privacyStatus"] = "public"
    else:
        status["privacyStatus"] = "private"
        if it["modo"] == "agendar":
            status["publishAt"] = para_utc(it["publicar"]).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    return {
        "snippet": {"title": it["titulo"], "description": descricao, "tags": it["tags"],
                    "categoryId": CATEGORIA_JOGOS, "defaultLanguage": "pt-BR", "defaultAudioLanguage": "pt-BR"},
        "status": status,
    }


def enviar_video(yt, ficheiro, body):
    """Upload resumível em pedaços de 8 MB, com novas tentativas em erros temporários de rede/servidor."""
    media = MediaFileUpload(str(ficheiro), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    pedido = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resposta, tentativa = None, 0
    while resposta is None:
        try:
            estado, resposta = pedido.next_chunk()
            if estado:
                print(f"    {int(estado.progress() * 100)} %", end="\r")
            tentativa = 0
        except HttpError as e:
            if e.resp.status not in ERROS_TEMPORARIOS:
                raise
            tentativa += 1
        except (ConnectionError, socket.timeout, TimeoutError):
            tentativa += 1
        if tentativa:
            if tentativa > 8:
                raise RuntimeError("upload falhou depois de 8 tentativas")
            espera = min(60, 2 ** tentativa) + random.random()
            print(f"    erro temporário, nova tentativa em {espera:.0f} s...")
            time.sleep(espera)
    print("    100 %")
    return resposta["id"]


def confirmar(yt, video_id):
    """Pergunta à API pelo vídeo acabado de enviar (prova de que o upload ficou registado)."""
    for _ in range(5):
        r = yt.videos().list(part="status,snippet", id=video_id).execute()
        if r.get("items"):
            return r["items"][0]
        time.sleep(3)
    return None


def registar(linha):
    novo = not HISTORICO.exists()
    with HISTORICO.open("a", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS)
        if novo:
            w.writeheader()
        w.writerow(linha)


def campeao_do_projeto(projeto):
    f = PASTA / "trabalho" / projeto / "projeto.json"
    return json.loads(f.read_text(encoding="utf-8")).get("campeao") if f.exists() else None


def campeao_do_item(it):
    """08/12: as produções de dezembro não têm projeto.json e os longos ficavam fora da playlist em silêncio.
    Agora tenta projeto.json, depois o campo "campeao", depois as tags e o título do lote."""
    camp = campeao_do_projeto(it.get("projeto", "")) or it.get("campeao")
    if camp:
        return camp
    texto = " ".join(it.get("tags", [])) + " " + it.get("titulo", "")
    for nome in ("Veigar", "Miss Fortune"):
        if nome.lower() in texto.lower():
            return nome
    return None


def publicar(caminho_lote, simular=False):
    lote = json.loads(caminho_lote.read_text(encoding="utf-8"))
    print(f"Lote: {caminho_lote.name} — {len(lote['itens'])} vídeos")
    problemas = validar(lote)
    import integridade   # 22/11 (regra 10): sha256 do MASTER tem de bater com o selo do lote; PREVIEW nunca sobe
    lote, probs_int = integridade.invalidar_se_mudou(caminho_lote)
    problemas += probs_int
    from producao import faltas_equipe   # 08/12: sem Gemini + Codex registrados, lote novo não sobe
    problemas += faltas_equipe(lote)
    problemas += faltas_b10(lote)        # 18/12: produção, técnica, tratamento e embalagem B10
    for p in problemas:
        print("  PROBLEMA:", p)
    if not lote.get("aprovado"):
        print("  O lote NÃO está aprovado (falta o \"aprovado\" do Bruno).")
    if simular:
        enviados = ja_enviados()
        for it in sorted(lote["itens"], key=lambda i: i["tipo"] != "longo"):
            if it["ficheiro"] in enviados:
                print(f"  já enviado: {Path(it['ficheiro']).name} → {enviados[it['ficheiro']]['link']}")
                continue
            b = corpo(it, it["descricao"])
            quando = b["status"].get("publishAt", b["status"]["privacyStatus"])
            mb = (PASTA / it["ficheiro"]).stat().st_size / 1024 / 1024 if (PASTA / it["ficheiro"]).exists() else 0
            print(f"  [simulação] {it['tipo']:5} {mb:6.1f} MB  {quando}  {it['titulo']}")
            destinos = (it.get("playlists") or playlists_para(it["tipo"], campeao_do_item(it)))
            print(f"               playlist: {', '.join(destinos) or '(nenhuma)'}")
        print("Simulação concluída: nada foi enviado." if not problemas else "Simulação: corrigir os problemas acima.")
        return
    if problemas or not lote.get("aprovado"):
        raise SystemExit("Envio cancelado.")

    yt = build("youtube", "v3", credentials=obter_credenciais(interativo=False))
    enviados = ja_enviados()
    link_longo = next((enviados[i["ficheiro"]]["link"] for i in lote["itens"]
                       if i["tipo"] == "longo" and i["ficheiro"] in enviados), None)
    avisos = []
    for it in sorted(lote["itens"], key=lambda i: i["tipo"] != "longo"):  # longo primeiro
        ficheiro = PASTA / it["ficheiro"]
        if it["ficheiro"] in enviados:
            print(f"  já enviado, a saltar: {ficheiro.name}")
            continue
        descricao = it["descricao"].replace("{LINK_LONGO}", link_longo or "(link no canal)")
        body = corpo(it, descricao)
        print(f"  a enviar {it['tipo']}: {it['titulo']}")
        try:
            video_id = enviar_video(yt, ficheiro, body)
        except HttpError as e:
            if "quotaExceeded" in str(e) or "uploadLimitExceeded" in str(e):
                print("  Limite diário da API atingido: o resto do lote fica para amanhã (corre de novo).")
                break
            raise
        link = f"https://youtube.com/shorts/{video_id}" if it["tipo"] == "short" else f"https://youtu.be/{video_id}"
        if it["tipo"] == "longo":
            link_longo = link

        if it.get("thumbnail"):
            try:
                yt.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(PASTA / it["thumbnail"]))).execute()
            except HttpError as e:
                avisos.append(f"{ficheiro.name}: thumbnail não aceite ({e.resp.status}) — "
                              "o canal precisa de verificação por telefone (youtube.com/verify)")

        video = confirmar(yt, video_id)
        real = video["status"]["privacyStatus"] if video else "?"
        estado = "confirmado" if video else "por confirmar"
        if video and body["status"].get("publishAt") and not video["status"].get("publishAt"):
            estado = "agendamento recusado"
            avisos.append(f"{ficheiro.name}: ficou privado sem agendamento (projeto da API ainda não auditado) — "
                          "agendar à mão no YouTube Studio")
        if video and body["status"]["privacyStatus"] == "public" and real != "public":
            estado = "bloqueado em privado"
            avisos.append(f"{ficheiro.name}: o YouTube manteve-o privado (projeto não auditado) — publicar no Studio")
        registar({"data_upload": datetime.now(LISBOA).strftime("%Y-%m-%d %H:%M"), "projeto": it["projeto"],
                  "tipo": it["tipo"], "ficheiro": it["ficheiro"], "titulo": it["titulo"], "video_id": video_id,
                  "link": link, "modo": it["modo"],
                  "publicar_lisboa": it.get("publicar", "") if it["modo"] == "agendar" else "",
                  "privacidade_pedida": body["status"]["privacyStatus"], "privacidade_real": real, "estado": estado})
        print(f"    {link}  ({real}, {estado})")
        for pl in (it.get("playlists") or playlists_para(it["tipo"], campeao_do_item(it))):
            try:
                if adicionar(yt, pl, video_id):
                    print(f"    + playlist: {pl}")
                else:
                    avisos.append(f"{ficheiro.name}: playlist '{pl}' não existe (correr organizar_canal.py)")
            except HttpError as e:
                avisos.append(f"{ficheiro.name}: não entrou na playlist '{pl}' ({e.resp.status}) — pôr à mão no Studio")
        # 22/11 (AGENTS.md regra 5 + DIRETRIZES B8): o MASTER publicado e a miniatura FICAM no PC. A regra antiga
        # ("upload confirmado → apagar") apagava sem Lixeira e sumiu com os MASTERs do lote da live de 22/11.
        # Limpeza só com o "aprovado" do Bruno, via reciclar.py (Lixeira).

    # regra do Bruno (02/11): as gravações da lista "arquivar" de um lote aprovado vão para o arquivo do Google Drive
    arquivo = Path(r"G:\Meu Drive\bruntosta-arquivo\pipeline")
    for a in lote.get("arquivar", []):
        origem = Path(a["ficheiro"])
        if not origem.exists():
            continue
        if not arquivo.exists():
            print(f"  NÃO arquivada (Google Drive não está ligado): {origem.name}")
            continue
        destino = arquivo / origem.name
        tamanho = origem.stat().st_size
        shutil.move(str(origem), str(destino))
        ok = destino.exists() and destino.stat().st_size == tamanho
        print(f"  {'Arquivada no Drive' if ok else 'ATENÇÃO, confirmar no Drive'}: {origem.name}")
    if lote.get("apagar"):  # lotes antigos (antes de 02/11): Reciclagem
        from reciclar import para_reciclagem
        for a in lote["apagar"]:
            ok, info = para_reciclagem(a["ficheiro"])
            print(f"  {'Reciclagem' if ok else 'NÃO apagada'}: {Path(a['ficheiro']).name} ({info})")

    for a in avisos:
        print("  AVISO:", a)
    print(f"Histórico: {HISTORICO}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    publicar(Path(args[0]) if args else lote_mais_recente(), simular="--simular" in sys.argv)
