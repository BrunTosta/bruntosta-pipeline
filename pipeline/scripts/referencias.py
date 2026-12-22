"""BRUNTOSTA — DIRETOR DE REFERÊNCIAS (agente de pesquisa de edição, 21/11).

Pesquisa vídeos de LoL (prioridade: Brasil/Portugal), faz o Gemini ASSISTIR (link do YouTube direto na API) e
extrair TÉCNICAS (ritmo, legendas, zoom, SFX, informação de build, humor, abertura, CTA), guarda tudo numa
biblioteca e o Codex transforma a biblioteca num guia aplicável ao BrunTosta. Aprende técnica; nunca copia
vídeo, miniatura, marca ou material de outro criador.

Uso:
  .venv\\Scripts\\python.exe scripts\\referencias.py buscar "melhores jogadas lol" [--shorts] [--max 8]
  .venv\\Scripts\\python.exe scripts\\referencias.py analisar <url_ou_id> [<url2> ...]
  .venv\\Scripts\\python.exe scripts\\referencias.py rodada [--n 4]      (busca padrão + analisa os melhores novos)
  .venv\\Scripts\\python.exe scripts\\referencias.py guia                (Codex escreve referencias/biblioteca/GUIA.md)
  .venv\\Scripts\\python.exe scripts\\referencias.py resumo              (texto curto do guia para os outros agentes)
  .venv\\Scripts\\python.exe scripts\\referencias.py registro            (referencias/REGISTRO.md: consultadas, técnicas, experimentos)

Diretriz B3b (22/11): estudo flexível, sem quantidade mínima; técnica observada não vira efeito obrigatório.
Cada análise grava QUEM VIU o quê ("_fonte.analise_feita_por"); o Codex só lê as análises, nunca é dado como quem assistiu.
Nada é baixado: o Gemini recebe o link público do YouTube.

Biblioteca: referencias/biblioteca/
  candidatos.json   resultados de busca (id, título, canal, views, duração, data)
  <video_id>.json   análise técnica feita pelo Gemini
  GUIA.md           síntese (o que aplicar, o que testar, o que evitar) — os agentes leem o resumo dele
Busca: YouTube Data API com a autorização que o pipeline já tem (cota grátis diária; search = 100 unidades).
"""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rede_ipv4  # noqa: E402,F401
import agentes as ag  # noqa: E402

PASTA = Path(__file__).resolve().parent.parent
BIB = PASTA / "referencias" / "biblioteca"
CONSULTAS_PADRAO = [
    ("league of legends melhores jogadas", False), ("lol highlights pentakill", False),
    ("league of legends shorts engraçado", True), ("lol outplay shorts", True),
    ("league of legends partida comentada", False), ("adc lol gameplay", False),
]
PEDIDO_ANALISE = """Você é o DIRETOR DE REFERÊNCIAS do canal BrunTosta (LoL, ADC, humor, 2 comentaristas de IA: Rita e Gomes).
Assista a este vídeo de outro criador. NÃO descreva para copiar: extraia TÉCNICAS reutilizáveis.
Responda JSON com:
 "formato": "short" | "longo",
 "gancho": {"primeiros_3s": "...", "por_que_funciona": "..."},
 "ritmo": {"cortes_por_minuto_estimado": n, "usa_aceleracao": bool, "tempo_morto": "como lida"},
 "legendas": {"estilo": "...", "posicao": "...", "palavras_destaque": bool},
 "zoom_e_camera": "...", "efeitos_sonoros": "...", "musica": "...",
 "informacao_de_jogo": {"mostra_build_runas_itens": bool, "como": "...", "quando": "..."},
 "humor_e_personalidade": "...", "webcam": "...", "encerramento_cta": "...",
 "narrativa": "como o vídeo conta a história (setup, virada, payoff) e segura a retenção",
 "comentaristas": "se há co-apresentador, narrador ou voz externa: como entra, quando fica quieto, como reage; ideia para a Rita e o Gomes (IAs comentaristas do BrunTosta) sem copiar",
 "tecnicas": [ {"nome": "...", "descricao": "...", "segundo_exemplo": n, "aplicavel_ao_bruntosta": "como adaptar sem copiar", "risco": "..."} ],
 "o_que_evitar": ["..."],
 "nota_edicao": 1-10
Seja concreto (segundos). Não invente o que não viu."""


def yt():
    from googleapiclient.discovery import build
    from auth_youtube import obter_credenciais
    return build("youtube", "v3", credentials=obter_credenciais(interativo=False), cache_discovery=False)


def dur_iso(s):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    h, mi, se = (int(x or 0) for x in m.groups()) if m else (0, 0, 0)
    return h * 3600 + mi * 60 + se


def carregar(nome, padrao):
    f = BIB / nome
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else padrao


def salvar(nome, dados):
    BIB.mkdir(parents=True, exist_ok=True)
    (BIB / nome).write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")


def buscar(consulta, shorts=False, maximo=8, dias=120):
    api = yt()
    depois = (datetime.now(timezone.utc) - timedelta(days=dias)).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = api.search().list(q=consulta, part="id", type="video", maxResults=25, order="viewCount",
                          relevanceLanguage="pt", regionCode="BR", publishedAfter=depois,
                          videoDuration="short" if shorts else "medium").execute()
    ids = [i["id"]["videoId"] for i in r.get("items", [])]
    if not ids:
        return []
    v = api.videos().list(id=",".join(ids), part="snippet,statistics,contentDetails").execute()
    achados = []
    for it in v.get("items", []):
        d = dur_iso(it["contentDetails"]["duration"])
        if shorts and d > 180:
            continue
        if re.search(r"cosplay|asmr|music video|trailer|cinematic", it["snippet"]["title"], re.I):
            continue  # fora do tema: não é edição de gameplay
        achados.append({"id": it["id"], "titulo": it["snippet"]["title"], "canal": it["snippet"]["channelTitle"],
                        "views": int(it["statistics"].get("viewCount", 0)), "duracao_s": d,
                        "publicado": it["snippet"]["publishedAt"][:10], "idioma": it["snippet"].get("defaultAudioLanguage"),
                        "consulta": consulta, "formato": "short" if d <= 180 else "longo"})
    achados.sort(key=lambda x: -x["views"])
    cand = {c["id"]: c for c in carregar("candidatos.json", [])}
    for a in achados[:maximo]:
        cand.setdefault(a["id"], a)
    salvar("candidatos.json", list(cand.values()))
    return achados[:maximo]


def vid_id(u):
    m = re.search(r"(?:v=|shorts/|youtu\.be/)([\w-]{11})", u)
    return m.group(1) if m else u


def analisar(url):
    vid = vid_id(url)
    if (BIB / f"{vid}.json").exists():
        return carregar(f"{vid}.json", {})
    link = f"https://www.youtube.com/watch?v={vid}"
    # O Gemini aceita link público do YouTube como arquivo (sem baixar nada para o PC).
    corpo_extra = {"file_data": {"file_uri": link, "mime_type": "video/*"}}
    txt, mod = _gemini_com_partes([corpo_extra], PEDIDO_ANALISE, tarefa=f"referencia:{vid}")
    dados = json.loads(txt)
    if isinstance(dados, list):  # às vezes o Gemini devolve [ {...} ]
        dados = next((d for d in dados if isinstance(d, dict)), {"tecnicas": dados})
    info = {c["id"]: c for c in carregar("candidatos.json", [])}.get(vid, {})
    dados["_fonte"] = {"id": vid, "link": link, "titulo": info.get("titulo"), "canal": info.get("canal"),
                       "views": info.get("views"), "analisado_em": datetime.now().isoformat(timespec="seconds"),
                       "modelo": mod,
                       "analise_feita_por": "Gemini assistiu ao vídeo pelo link público do YouTube (sem download), resolução de mídia LOW",
                       "direitos": "só estudo de técnica; nenhum trecho, imagem, música ou marca do criador é reutilizado"}
    salvar(f"{vid}.json", dados)
    return dados


def _gemini_com_partes(partes, prompt, tarefa):
    import requests
    import time
    corpo = {"contents": [{"parts": partes + [{"text": prompt}]}],
             "generationConfig": {"responseMimeType": "application/json", "mediaResolution": "MEDIA_RESOLUTION_LOW"}}
    erros = []
    for rodada in range(3):
        for m in ag.GEMINI_MODELOS:
            t0 = time.time()
            try:
                r = requests.post(f"{ag.API}/v1beta/models/{m}:generateContent", headers={"x-goog-api-key": ag._chave()},
                                  json=corpo, timeout=420)
                if r.status_code == 200:
                    d = r.json()
                    ag._log(agente="gemini", modelo=d.get("modelVersion", m), tarefa=tarefa, ok=True,
                            seg=round(time.time() - t0, 1), tokens=d.get("usageMetadata", {}).get("totalTokenCount"))
                    return "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"]), m
                erros.append(f"{m}: HTTP {r.status_code} {r.text[:120]}")
            except Exception as e:  # noqa: BLE001
                erros.append(f"{m}: {type(e).__name__}")
            ag._log(agente="gemini", modelo=m, tarefa=tarefa, ok=False, seg=round(time.time() - t0, 1), erro=erros[-1])
        time.sleep(30 * (rodada + 1))
    raise ag.AgenteIndisponivel(" | ".join(erros[-4:]))


def rodada(n=4):
    novos = []
    for consulta, sh in CONSULTAS_PADRAO:
        try:
            novos += buscar(consulta, sh, maximo=4)
        except Exception as e:  # noqa: BLE001
            print(f"  busca '{consulta}' falhou: {e}")
    feitos = {p.stem for p in BIB.glob("*.json")}
    # mistura: metade Shorts, metade longos, os mais vistos ainda não analisados
    fila = sorted({c["id"]: c for c in novos if c["id"] not in feitos}.values(), key=lambda c: -c["views"])
    escolha = [c for c in fila if c["formato"] == "short"][: (n + 1) // 2] + [c for c in fila if c["formato"] == "longo"][: n // 2]
    ok = []
    for c in escolha:
        try:
            analisar(c["id"])
            ok.append(c)
            print(f"  analisado: {c['titulo'][:60]} ({c['canal']}, {c['views']:,} views)")
        except Exception as e:  # noqa: BLE001
            print(f"  falhou {c['id']}: {e}")
    return ok


def guia():
    analises = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in BIB.glob("*.json")
                if p.stem not in ("candidatos",)}
    if not analises:
        raise SystemExit("Biblioteca vazia: rode 'referencias.py rodada' primeiro.")
    identidade = (PASTA / "config" / "identidade_visual.md")
    pedido = f"""Você é o diretor criativo do canal BrunTosta (LoL, ADC, humor, comentaristas de IA Rita e Gomes, webcam do Bruno
com reações reais). Em analises/ estão {len(analises)} análises técnicas (feitas pelo Gemini) de vídeos de outros criadores.
{"Em identidade_visual.md está a identidade visual atual do canal." if identidade.exists() else ""}
Escreva em PT-BR um GUIA.md curto e prático:
## Padrões que se repetem nos melhores (com quais vídeos mostram isso: use o id)
## Aplicar já no BrunTosta (máx. 6 itens; para cada: técnica, como adaptar SEM copiar, onde no pipeline: longo/Short/miniatura)
## Testar como experimento (máx. 4; hipótese + como medir: retenção, CTR, views)
## Evitar (máx. 5)
## Informação de build/runas/itens: o que os bons fazem e quando NÃO mostrar
Separe claramente o que é observado nos vídeos do que é hipótese. Você NÃO assistiu aos vídeos: só leu as análises do
Gemini; não escreva como se tivesse visto. Nenhuma técnica é obrigatória: são opções para o editor decidir caso a caso. Nada de copiar identidade visual de ninguém.
NÃO tente criar arquivos: responda APENAS com o conteúdo Markdown do guia, sem cercas de código e sem comentários."""
    anexos = {f"analises/{k}.json": json.dumps(v, ensure_ascii=False) for k, v in analises.items()}
    if identidade.exists():
        anexos["identidade_visual.md"] = identidade.read_text(encoding="utf-8")
    # o Codex lê arquivos numa pasta isolada; subpasta via nomes simples
    anexos = {k.replace("/", "__"): v for k, v in anexos.items()}
    txt, _ = ag.codex(pedido.replace("analises/", "arquivos analises__*.json"), anexos_texto=anexos, timeout=900,
                      tarefa="referencias:guia")
    m_ = re.search(r"```(?:md|markdown)?\n(.*?)```", txt, re.S)
    if m_:
        txt = m_.group(1)
    (BIB / "GUIA.md").write_text(f"<!-- gerado {datetime.now():%d/%m/%Y %H:%M} a partir de {len(analises)} análises -->\n"
                                 "> Quem viu o quê: o Gemini assistiu a cada vídeo pelo link; o Codex escreveu este guia lendo só as "
                                 "análises do Gemini (não viu os vídeos). Opções de repertório, não regras.\n\n"
                                 + ag.corrigir_texto(txt), encoding="utf-8")
    return BIB / "GUIA.md"


def resumo(max_chars=1800):
    g = BIB / "GUIA.md"
    if not g.exists():
        return ""
    t = g.read_text(encoding="utf-8")
    ini = t.find("## Aplicar")
    return (t[ini:] if ini >= 0 else t)[:max_chars]


def registro():
    """referencias/REGISTRO.md: o que foi consultado, por quem, técnicas e o que parece promissor (gerado da biblioteca)."""
    linhas = ["# Registro de referências externas (diretriz B3b — gerado por `referencias.py registro`)", "",
              "Estudo de técnica, nunca cópia. Nenhum vídeo baixado. Técnica listada aqui é opção, não efeito obrigatório.", ""]
    exp = carregar("experimentos.json", [])
    for p in sorted(BIB.glob("*.json")):
        if p.stem in ("candidatos", "experimentos"):
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        f = d.get("_fonte", {})
        linhas += [f"## {f.get('titulo') or p.stem} — {f.get('canal') or '?'}",
                   f"- Link: {f.get('link', p.stem)} · formato {d.get('formato', '?')} · analisado {str(f.get('analisado_em', '?'))[:10]}",
                   f"- Quem analisou: {f.get('analise_feita_por', 'Gemini pelo link (registro anterior a 22/11)')}"]
        for t in d.get("tecnicas", [])[:6]:
            if isinstance(t, dict):
                linhas.append(f"  - **{t.get('nome', '?')}** (s {t.get('segundo_exemplo', '?')}): {t.get('aplicavel_ao_bruntosta', '')}")
        linhas.append("")
    linhas += ["## Experiências que parecem promissoras para o BrunTosta", ""]
    linhas += [f"- {e.get('data', '?')} · {e.get('ideia')} — origem: {e.get('origem')} · estado: {e.get('estado', 'ideia')}"
               for e in exp] or ["- (nenhuma registrada ainda; o coordenador anota em referencias/biblioteca/experimentos.json)"]
    out = PASTA / "referencias" / "REGISTRO.md"
    out.write_text(chr(10).join(linhas) + chr(10), encoding="utf-8")
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
    elif a[0] == "buscar":
        for c in buscar(a[1], "--shorts" in a, int(a[a.index("--max") + 1]) if "--max" in a else 8):
            print(f"  {c['views']:>10,}  {c['formato']:<5} {c['id']}  {c['titulo'][:70]}  ({c['canal']})")
    elif a[0] == "analisar":
        for u in a[1:]:
            d = analisar(u)
            print(json.dumps({k: d.get(k) for k in ("formato", "gancho", "nota_edicao")}, ensure_ascii=False))
    elif a[0] == "rodada":
        rodada(int(a[a.index("--n") + 1]) if "--n" in a else 4)
    elif a[0] == "guia":
        print(guia())
    elif a[0] == "resumo":
        print(resumo())
    elif a[0] == "registro":
        print(registro())
