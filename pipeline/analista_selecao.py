"""analista_selecao.py — na seleção de campeões, a Rita lê as DUAS composições e indica runas, itens e feitiços
para ESTA partida (04/12, pedido do Bruno).

Base (dados > palpite): build do campeão no guia_lol (U.GG Esmeralda+, a média de milhões de partidas, como o
blitz.gg) + composição dos dois times. O Gemini só ADAPTA a base à composição; nomes de itens e runas são conferidos
com o Data Dragon oficial (pt_BR): o que não existir é descartado, nunca falado.
Feitiços (preferência do Bruno): Veigar e magos = Flash + Teleporte; Miss Fortune = adapta (Curar/Purificar/Exaustão).

Uso no coach: analisar(estado_da_selecao, chave_gemini) → {"fala": ..., "cartao": ..., "ok": bool} em ~3–6 s.
Teste: .venv\\Scripts\\python.exe analista_selecao.py   (seleção simulada, mostra o resultado e o tempo)
"""
import json
import os
import re
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
# 04/12: lite primeiro (~2–4 s; a seleção final dá ~30 s). O 3.5-flash deu 503 por demanda no teste.
MODELOS = [m for m in os.environ.get("SELECAO_MODELOS", "gemini-3.1-flash-lite,gemini-3.5-flash").split(",") if m]
MAGOS_TP = {"veigar", "lux", "syndra", "orianna", "viktor", "xerath", "vel'koz", "ziggs", "annie", "brand",
            "malzahar", "anivia", "cassiopeia", "ryze", "azir", "hwei", "aurora", "mel", "taliyah", "lissandra"}
FEITICOS_DD = {"Flash", "Teleporte", "Curar", "Purificar", "Exaustão", "Incendiar", "Barreira", "Fantasma", "Golpear"}

SISTEMA = """Você é a Rita, coach de LoL de um streamer brasileiro (Bruno). Na seleção de campeões você recebe a
composição dos dois times e a build-base do campeão dele (estatística de partidas Esmeralda+). Sua tarefa:
adaptar a build-base a ESTA composição, em português do Brasil, com gíria de LoL BR.
Regras:
- Parta da build-base. Mude só o que a composição justifica e diga o PORQUÊ em poucas palavras (ex.: "eles têm 3
  de dano mágico" → Botas de Mercúrio; "muito controle" → Purificar).
- Use SOMENTE nomes oficiais em português (como no cliente). Se não tiver certeza de um nome, não cite o item.
- Feitiços: siga a preferência informada.
- Nunca fale de recarga de habilidade do inimigo.
Responda SÓ com JSON:
{"runa_principal": "...", "arvore_principal": "...", "arvore_secundaria": "...", "feiticos": ["...", "..."],
 "inicio": ["..."], "nucleo": ["...", "...", "..."], "situacional": [{"item": "...", "quando": "..."}],
 "perigo": "quem ou o que mais ameaça você nessa composição, em até 10 palavras",
 "fala": "o que a Rita fala em voz alta: no máximo 2 frases curtas, direto ao ponto"}"""


def _oficiais():
    """Nomes oficiais pt_BR do Data Dragon (itens e runas) já em cache."""
    import loja
    loja._carregar()
    itens = {v["name"].lower(): v["name"] for v in (loja._itens or {}).values()}
    runas = {}
    pastas = sorted((AQUI / "recursos" / "ddragon").glob("*/runesReforged.json"),
                    key=lambda p: [int(x) for x in p.parent.name.split(".")])
    if pastas:
        for arvore in json.loads(pastas[-1].read_text(encoding="utf-8")):
            runas[arvore["name"].lower()] = arvore["name"]
            for slot in arvore["slots"]:
                for r in slot["runes"]:
                    runas[r["name"].lower()] = r["name"]
    return itens, runas


def itens_permitidos(campeao: str) -> list:
    """Itens finais da Summoner's Rift (pt_BR) do perfil do campeão + botas, para o modelo escolher só daqui."""
    import loja
    loja._carregar()
    tags = (loja._campeoes.get(campeao.lower()) or {}).get("tags", ["Mage"])
    alvo = {t for tag in tags for t in loja.PERFIL.get(tag, [])} | {"Armor", "SpellBlock", "Health"}
    nomes = {d["name"] for iid, d in (loja._itens or {}).items()
             if loja._final_de_sr(iid, d) and alvo & set(d.get("tags", []))}
    botas = {d["name"] for iid, d in (loja._itens or {}).items() if "Boots" in d.get("tags", [])
             and d.get("maps", {}).get("11") and d.get("gold", {}).get("total", 0) >= 900 and len(iid) <= 4}
    return sorted(nomes | botas)


def feiticos_preferidos(campeao: str) -> str:
    c = campeao.lower()
    if c in MAGOS_TP:
        return "Flash + Teleporte (preferência fixa do Bruno para Veigar e magos)."
    if c == "miss fortune":
        return "Flash + o segundo feitiço ADAPTADO à composição (Curar, Purificar, Exaustão ou Barreira)."
    return "Flash + o segundo feitiço mais comum da build-base, adaptado se a composição pedir."


def _validar(r: dict, itens: dict, runas: dict) -> dict:
    def item_ok(n):
        return itens.get(str(n).strip().lower())
    for k in ("inicio", "nucleo"):
        r[k] = [item_ok(x) for x in r.get(k, []) if item_ok(x)]
    r["situacional"] = [{"item": item_ok(s.get("item")), "quando": s.get("quando", "")}
                        for s in r.get("situacional", []) if isinstance(s, dict) and item_ok(s.get("item"))]
    for k in ("runa_principal", "arvore_principal", "arvore_secundaria"):
        r[k] = runas.get(str(r.get(k, "")).strip().lower(), "")
    r["feiticos"] = [f for f in r.get("feiticos", []) if f in FEITICOS_DD]
    return r


def cartao(r: dict) -> str:
    linhas = []
    if r.get("runa_principal"):
        linhas.append(f"RUNAS: {r['runa_principal']} ({r.get('arvore_principal', '')} + {r.get('arvore_secundaria', '')})")
    if r.get("feiticos"):
        linhas.append("FEITIÇOS: " + " + ".join(r["feiticos"]))
    if r.get("inicio"):
        linhas.append("INÍCIO: " + ", ".join(r["inicio"]))
    if r.get("nucleo"):
        linhas.append("NÚCLEO: " + " → ".join(r["nucleo"]))
    for s in r.get("situacional", [])[:3]:
        linhas.append(f"SE PRECISAR: {s['item']} ({s['quando']})")
    if r.get("perigo"):
        linhas.append("PERIGO: " + r["perigo"])
    return "\n".join(linhas)


def analisar(estado: dict, chave: str) -> dict:
    t0 = time.time()
    import guia_lol
    from google import genai
    from google.genai import types
    camp, pos = estado.get("campeao", ""), estado.get("posicao", "")
    base = ""
    try:
        base = guia_lol.build(camp, guia_lol.rota(pos)) if guia_lol.disponivel() else ""
    except Exception:
        base = ""
    retrato = (f"Campeão do Bruno: {camp} ({pos}).\nAliados: {', '.join(estado.get('aliados', []))}.\n"
               f"Inimigos: {', '.join(estado.get('inimigos', []))}.\n"
               f"Build-base (estatística): {base or 'indisponível; use o padrão mais comum do campeão'}.\n"
               f"Feitiços: {feiticos_preferidos(camp)}\n"
               f"Itens permitidos (escolha SÓ destes, nome exato; a build-base pode estar em inglês, traduza para um "
               f"destes): {'; '.join(itens_permitidos(camp))}.\n"
               "Início: Anel de Doran / Lâmina de Doran / Escudo de Doran / Poção de Vida / itens de suporte.")
    cli = genai.Client(api_key=chave)
    erro = ""
    for modelo in MODELOS:
        try:
            resp = cli.models.generate_content(
                model=modelo, contents=retrato,
                config=types.GenerateContentConfig(system_instruction=SISTEMA, max_output_tokens=700,
                                                   response_mime_type="application/json"))
            texto = (resp.text or "").strip()
            r = json.loads(re.sub(r"^```(json)?|```$", "", texto).strip())
            itens, runas = _oficiais()
            r = _validar(r, itens, runas)
            r.update(ok=True, modelo=modelo, segundos=round(time.time() - t0, 1), cartao=cartao(r), base=base)
            return r
        except Exception as e:
            erro = str(e)[:200]
    return {"ok": False, "erro": erro, "segundos": round(time.time() - t0, 1)}


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(AQUI))
    from coach_live import GEMINI_KEY  # noqa: E402
    teste = {"campeao": "Veigar", "posicao": "mid", "aliados": ["Veigar", "Jinx", "Leona", "Lee Sin", "Darius"],
             "inimigos": ["Syndra", "Kai'Sa", "Nautilus", "Elise", "Malphite"]}
    print(json.dumps(analisar(teste, GEMINI_KEY), ensure_ascii=False, indent=1))
