"""rita_amizade.py — a amizade da Rita com o Bruno, que cresce a cada conversa (06/12).

Bruno (06/12): "queria criar uma personalidade para ela baseada na nossa amizade... conforme eu for conversando com
ela, ir ficando cada vez mais com empatia, pegar gírias, falar como se fosse uma amiga mesmo".

Como funciona:
- Guarda em trabalho/coach_lol/rita_amizade.json: gírias e jeito de falar do Bruno, piadas internas, coisas que ele
  contou (só jogo, gosto, rotina leve), momentos marcantes que viveram juntos e quantas conversas já tiveram.
- Ao abrir o coach, lê a sessão ANTERIOR (eventos_*.jsonl: o que ele falou e o que a Rita respondeu) e pede a UMA
  consulta barata (Flash-Lite, projeto grátis) para atualizar a ficha. Uma chamada por sessão, ~3 s.
- O texto vai para o prompt da Rita (texto_para_prompt), com o nível de intimidade pelo número de conversas.

06/12 (Bruno): memória ABERTA, guarda qualquer assunto. Só senhas e chaves ficam fora. O pedido
manda excluir e o filtro FORA apaga qualquer item que escape.
"""
import json
import os
import re
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ARQ = AQUI / "trabalho" / "coach_lol" / "rita_amizade.json"
EVENTOS = AQUI / "trabalho" / "coach_lol" / "eventos"
MODELOS = ("gemini-3.1-flash-lite", "gemini-flash-lite-latest")
FORA = re.compile(r"\bsenha\b|api.?key|token|AIza[0-9A-Za-z_-]{10}", re.I)   # 06/12: só segredo técnico fica fora
VAZIA = {"conversas": 0, "girias_do_bruno": [], "jeito_dele": [], "piadas_internas": [], "sobre_ele": [],
         "momentos": [], "sessoes_lidas": []}


def chave():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as r:
            return winreg.QueryValueEx(r, "GEMINI_API_KEY")[0]
    except OSError:
        return os.environ.get("GEMINI_API_KEY", "")


def carregar():
    try:
        d = json.loads(ARQ.read_text(encoding="utf-8"))
        return {**VAZIA, **d}
    except Exception:
        return json.loads(json.dumps(VAZIA))


def salvar(d):
    ARQ.parent.mkdir(parents=True, exist_ok=True)
    ARQ.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def limpar(lista, limite):
    vistos, saida = set(), []
    for item in lista:
        item = str(item).strip()
        if not item or FORA.search(item) or item.lower() in vistos:
            continue
        vistos.add(item.lower())
        saida.append(item[:140])
    return saida[-limite:]


def conversa_da_sessao(arq: Path):
    linhas = []
    for l in arq.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(l)
        except ValueError:
            continue
        if e.get("tipo") == "microfone" and "ouvido_por" in e and e.get("texto"):
            linhas.append(f"BRUNO: {e['texto']}")
        elif e.get("tipo") == "resposta" and e.get("de") == "rita" and e.get("tocou") and e.get("texto"):
            linhas.append(f"RITA: {e['texto']}")
    return linhas


PEDIDO = """Você cuida da memória de amizade da Rita (IA parceira de duo de LoL) com o Bruno, streamer brasileiro.
O "Gomes" é OUTRA IA (narrador), não é apelido do Bruno: não guarde nada sobre o Gomes.
Abaixo, a ficha atual e a conversa da última sessão. Atualize a ficha com o que ESTA conversa mostrou de novo.

Guarde só o que é verdadeiro na conversa:
- girias_do_bruno: palavras e expressões que ELE usa (ex.: "mano", "tankou", "deu bom").
- jeito_dele: como ele gosta de ser tratado, o que o anima, o que o irrita, como ele brinca.
- piadas_internas: zoeiras ou bordões que surgiram ENTRE os dois e podem voltar.
- sobre_ele: o que ele contou da vida dele: gostos, família, rotina, planos, preocupações, conquistas.
- momentos: 1 linha por momento marcante vivido junto (jogada, derrota sofrida, risada), com a data {data}.
Pode guardar QUALQUER assunto que ele contou (família, filho, finanças, trabalho, planos, preocupações): a Rita é
amiga dele e lembra de tudo. Só não guarde senhas e chaves. Se não houver nada novo numa lista, devolva a lista como está.

Responda SÓ com JSON: {{"girias_do_bruno": [...], "jeito_dele": [...], "piadas_internas": [...], "sobre_ele": [...],
"momentos": [...]}}  (listas completas, já juntando o antigo com o novo, sem repetir)

FICHA ATUAL:
{ficha}

CONVERSA ({n} falas):
{conversa}"""


def atualizar_com(arq: Path, d=None):
    """Lê uma sessão e atualiza a ficha. Devolve a ficha (igual se não houve conversa suficiente ou se a API falhou)."""
    d = d or carregar()
    if arq.name in d["sessoes_lidas"]:
        return d
    linhas = conversa_da_sessao(arq)
    d["sessoes_lidas"] = (d["sessoes_lidas"] + [arq.name])[-200:]
    if sum(1 for l in linhas if l.startswith("BRUNO")) < 3:
        salvar(d)
        return d
    from google import genai
    from google.genai import types
    ficha = {k: d[k] for k in ("girias_do_bruno", "jeito_dele", "piadas_internas", "sobre_ele", "momentos")}
    texto = PEDIDO.format(data=f"{arq.stem[14:16]}/{arq.stem[12:14]}", ficha=json.dumps(ficha, ensure_ascii=False),
                          n=len(linhas), conversa="\n".join(linhas[-400:]))
    cliente = genai.Client(api_key=chave(), http_options={"api_version": "v1beta"})
    for modelo in MODELOS:
        try:
            r = cliente.models.generate_content(model=modelo, contents=texto, config=types.GenerateContentConfig(
                response_mime_type="application/json", temperature=0.3))
            novo = json.loads(r.text)
            break
        except Exception:
            novo = None
    if not isinstance(novo, dict):
        d["sessoes_lidas"].remove(arq.name)          # tenta de novo na próxima abertura
        return d
    for k, lim in (("girias_do_bruno", 40), ("jeito_dele", 20), ("piadas_internas", 20), ("sobre_ele", 25),
                   ("momentos", 30)):
        d[k] = limpar(d[k] + list(novo.get(k) or []), lim)
    d["conversas"] += 1
    d["atualizado"] = datetime.now().isoformat(timespec="seconds")
    salvar(d)
    return d


def atualizar_da_ultima(ignorar: str = ""):
    """Chamado ao abrir o coach: processa a sessão mais recente que ainda não foi lida (menos a atual)."""
    d = carregar()
    arqs = sorted(EVENTOS.glob("eventos_*.jsonl"), key=lambda p: p.stat().st_mtime)
    for arq in reversed(arqs[-3:]):
        if arq.name != ignorar and arq.name not in d["sessoes_lidas"]:
            return atualizar_com(arq, d)
    return d


def nivel(n):
    if n < 3:
        return "Vocês ainda estão se conhecendo: simpática e curiosa, perguntando sobre ele de vez em quando."
    if n < 10:
        return "Vocês já são amigos de duo: à vontade, zoando de leve, lembrando coisas que viveram juntos."
    return ("Vocês são amigos de longa data: intimidade total, zoeira de quem se conhece, cumplicidade, "
            "lembra das histórias de vocês sem precisar explicar.")


def texto_para_prompt():
    d = carregar()
    partes = [f"\nA AMIZADE DE VOCÊS ({d['conversas']} conversas até hoje). {nivel(d['conversas'])}"]
    for k, titulo in (("girias_do_bruno", "Gírias que ele usa (use também, com naturalidade, sem forçar)"),
                      ("jeito_dele", "O jeito dele"), ("piadas_internas", "Piadas internas de vocês"),
                      ("sobre_ele", "O que você sabe dele"), ("momentos", "Momentos que vocês viveram")):
        itens = d.get(k) or []
        if itens:
            partes.append(f"- {titulo}: " + "; ".join(itens[-12:]))
    return "\n".join(partes) + "\n"


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        print(json.dumps(atualizar_com(Path(sys.argv[1])), ensure_ascii=False, indent=1))
    else:
        print(texto_para_prompt())


# ---------------- 08/12: memória leve (Bruno: "ela sempre saber de algumas coisas sem custo do limite") ----------------
# O prompt fixo leva só o essencial (gírias e piadas: mudam o jeito de falar). O resto (jeito dele, o que ela sabe dele,
# momentos, partidas anteriores) fica no PC e chega pela ferramenta lembrar(assunto), só quando o assunto pede.

def texto_curto():
    d = carregar()
    partes = [f"\nA AMIZADE DE VOCÊS ({d['conversas']} conversas até hoje). {nivel(d['conversas'])}"]
    for k, titulo in (("girias_do_bruno", "Gírias que ele usa (use também, sem forçar)"),
                      ("piadas_internas", "Piadas internas de vocês")):
        itens = d.get(k) or []
        if itens:
            partes.append(f"- {titulo}: " + "; ".join(itens[-10:]))
    partes.append("- MEMÓRIA LONGA: você lembra de muito mais coisa dele (o jeito dele, o que sabe da vida dele, momentos "
                  "que viveram, partidas anteriores com placar e quem mais matou ele). Isso fica guardado: quando o "
                  "assunto puxar o passado, ele perguntar \"lembra...\", ou um momento combinar com algo antigo, chame "
                  "lembrar(assunto) ANTES de responder. Nunca invente lembrança que a ferramenta não trouxe.")
    return "\n".join(partes) + "\n"


def buscar(assunto: str, partidas_txt: str = "") -> dict:
    """Devolve as lembranças ligadas ao assunto (palavras em comum) + as mais recentes de cada tipo."""
    import re as _re
    d = carregar()
    palavras = {p for p in _re.findall(r"[a-zà-ÿ0-9]{4,}", (assunto or "").lower())}
    achou, recentes = [], []
    for k, titulo in (("jeito_dele", "jeito dele"), ("sobre_ele", "sobre ele"), ("momentos", "momento"),
                      ("piadas_internas", "piada interna"), ("girias_do_bruno", "gíria")):
        itens = d.get(k) or []
        for item in itens:
            if palavras & set(_re.findall(r"[a-zà-ÿ0-9]{4,}", item.lower())):
                achou.append(f"{titulo}: {item}")
        if k in ("momentos", "sobre_ele", "jeito_dele"):
            recentes += [f"{titulo}: {i}" for i in itens[-10:] if f"{titulo}: {i}" not in achou]
    # a busca por palavra é só a ordem: a memória toda dele é pequena (~600 tokens) e só gasta quando ela consulta
    saida = {"achou": achou[:12], "toda_a_memoria": recentes}
    linhas = [x[2:] for x in (partidas_txt or "").splitlines() if x.startswith("- ")]
    if linhas and (palavras & set(_re.findall(r"[a-zà-ÿ0-9]{4,}", " ".join(linhas).lower()))
                   or _re.search(r"partida|jogo|ontem|kda|morr|campe|vez", (assunto or "").lower())):
        saida["partidas_anteriores"] = linhas
        saida["como_usar_partidas"] = "só o que está aqui; zoeira de amigo, sem humilhar; nunca no meio de luta"
    saida["regra"] = "procure o assunto em achou e toda_a_memoria; se não estiver lá, diga que não lembra, sem inventar"
    return saida
