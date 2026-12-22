"""conhecimento_lol.py — fatos OFICIAIS de LoL para a Rita e o Gomes (21/11).

Por que existe: nos registros de 19/11, em 15 de 15 conversas sobre build/itens nenhuma ferramenta foi chamada — a
Rita e o Gomes responderam de memória (o modelo não conhece a atualização atual). Aqui o código acha os itens e
campeões citados na fala do Bruno e devolve o texto OFICIAL do Data Dragon da Riot (pt_BR, versão atual), que vai
junto com a fala para quem for responder. Só leitura de arquivos públicos da Riot; nada de mexer no jogo.

Uso no coach:  fatos = conhecimento_lol.fatos_da_fala("o que a Húbris dá?")   -> texto curto ou ""
Teste:        .venv\\Scripts\\python.exe conhecimento_lol.py "por que é bom comprar Ubris?"
"""
import difflib
import json
import re
import unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CACHE = AQUI / "recursos" / "ddragon"

# Como o Bruno fala x nome oficial em pt_BR (a transcrição também erra: "Ubris", "Gume", "coletora")
APELIDOS = {
    "ubris": "Húbris", "hubris": "Húbris", "gume": "Gume do Infinito", "ie": "Gume do Infinito", "infinity edge": "Gume do Infinito",
    "coletora": "A Coletora", "collector": "A Coletora", "sedenta": "Sedenta por Sangue", "bloodthirster": "Sedenta por Sangue",
    "lord dominik": "Lembranças do Lorde Dominik", "dominik": "Lembranças do Lorde Dominik",
    "bota de resistencia magica": "Passos de Mercúrio", "mercurio": "Passos de Mercúrio", "merc": "Passos de Mercúrio",
    "bota de armadura": "Botas Galvanizadas de Aço", "tabi": "Botas Galvanizadas de Aço",
    "berserker": "Grevas do Berserker", "bota de ataque": "Grevas do Berserker",
    "chapeu": "Capuz da Morte de Rabadon", "rabadon": "Capuz da Morte de Rabadon", "zhonya": "Ampulheta de Zhonya",
    "luden": "Eco de Luden", 
    "anjo": "Anjo Guardião", "guardian angel": "Anjo Guardião", "limpeza": "Cimitarra Mercurial", "qss": "Cimitarra Mercurial",
    "adaga": "Adaga", "espada longa": "Espada Longa",
}
ITENS_PEQUENOS_PERMITIDOS = {"Adaga", "Espada Longa", "Bota", "Capa de Agilidade"}


def _sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def _limpa_html(t):
    t = re.sub(r"<br\s*/?>", " ", t or "")
    t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"\s+", " ", t).strip()


_dados = None


def versao_atual():
    vs = [p.name for p in CACHE.glob("*") if p.is_dir() and p.name[:1].isdigit() and (p / "item.json").exists()]
    return max(vs, key=lambda v: [int(x) for x in v.split(".")]) if vs else None


def _carregar():
    global _dados
    if _dados is not None:
        return _dados
    v = versao_atual()
    _dados = {"versao": v, "itens": {}, "campeoes": {}}
    if not v:
        return _dados
    itens = json.loads((CACHE / v / "item.json").read_text(encoding="utf-8"))["data"]
    for iid, d in itens.items():
        if not d.get("maps", {}).get("11") or not d.get("gold", {}).get("purchasable") or len(iid) > 4:
            continue
        if d.get("requiredChampion") or "Consumable" in d.get("tags", []):
            continue
        nome = d["name"]
        texto = _limpa_html(d.get("description", ""))
        texto = re.sub(r"\b0(\.0)? (de|por)\b", r"um valor que cresce \2", texto)   # o Data Dragon deixa 0 no lugar do valor
        texto = re.sub(r"\babatid[oa]s?\b", "morto", texto)
        texto = re.sub(r"\babates?\b", "kill", texto)                      # regra do canal: nunca "abate"
        _dados["itens"][_sem_acento(nome)] = {"id": iid, "nome": nome, "ouro": d.get("gold", {}).get("total", 0),
                                               "texto": texto[:420],
                                               "tags": d.get("tags", [])}
    arq_c = CACHE / v / "champion.json"
    if arq_c.exists():
        for c in json.loads(arq_c.read_text(encoding="utf-8"))["data"].values():
            _dados["campeoes"][_sem_acento(c["name"])] = {"nome": c["name"], "titulo": c.get("title", ""),
                                                          "tipos": c.get("tags", []), "resumo": c.get("blurb", "")[:160]}
    return _dados


# frases soltas: "minha bota vai ter que ser de resistência mágica"
PADROES = [(r"\bbota\w*\b.{0,40}\bresistencia magica\b", "Passos de Mercúrio"),
           (r"\bbota\w*\b.{0,40}\barmadura\b", "Botas Galvanizadas de Aço"),
           (r"\bbota\w*\b.{0,40}\bvelocidade de ataque\b", "Grevas do Berserker")]


def achar_itens(fala, limite=3):
    d = _carregar()
    f = _sem_acento(fala)
    achados = [_sem_acento(nome) for pad, nome in PADROES if re.search(pad, f)]
    for apelido, oficial in sorted(APELIDOS.items(), key=lambda kv: -len(kv[0])):
        if re.search(rf"\b{re.escape(apelido)}\b", f):
            achados.append(_sem_acento(oficial))
            f = f.replace(apelido, " ")
    for chave, it in d["itens"].items():   # nome oficial completo citado
        if len(chave) >= 5 and re.search(rf"\b{re.escape(chave)}\b", f) and (it["ouro"] >= 1000 or it["nome"] in ITENS_PEQUENOS_PERMITIDOS):
            achados.append(chave)
    # palavras longas parecidas com um nome de item (transcrição errada), só para itens completos
    nomes = [k for k, it in d["itens"].items() if it["ouro"] >= 2200]
    for w in re.findall(r"[a-z]{6,}", f):
        m = difflib.get_close_matches(w, nomes, n=1, cutoff=0.86)
        if m:
            achados.append(m[0])
    vistos, res = set(), []
    for a in achados:
        it = d["itens"].get(a)
        if it and it["nome"] not in vistos:
            vistos.add(it["nome"])
            res.append(it)
    return res[:limite]


def achar_campeoes(fala, limite=2):
    d = _carregar()
    f = _sem_acento(fala)
    res = [c for k, c in d["campeoes"].items() if len(k) >= 3 and re.search(rf"\b{re.escape(k)}\b", f)]
    return res[:limite]


def fatos_da_fala(fala):
    """Texto curto para anexar à fala do Bruno, ou "" se ele não citou item/campeão."""
    d = _carregar()
    itens, camps = achar_itens(fala), achar_campeoes(fala)
    if not itens and not camps:
        return ""
    partes = [f"[DADOS OFICIAIS DA RIOT, atualização {d['versao']}; use só isto para falar de itens, sem completar de memória]"]
    for it in itens:
        partes.append(f"Item {it['nome']} ({it['ouro']} de ouro): {it['texto']}")
    for c in camps:
        partes.append(f"Campeão {c['nome']}, {c['titulo']} ({'/'.join(c['tipos'])}).")
    return " ".join(partes)


def kit_campeao(nome):
    """24/11: a Rita inventou que acumular Q aumenta o ALCANCE da ult do Veigar e chamou o E de "Arena de Eventos".
    Texto OFICIAL da passiva e das 4 habilidades (pt_BR, versão atual) para mandar no começo da partida."""
    try:
        import respawn_conteudo as rc
        cid = rc._id(nome)
        if not cid:
            return ""
        c, v = rc.campeao(cid)
    except Exception:
        return ""

    def curto(t, n=230):
        t = _limpa_html(t)
        t = re.sub(r"\babatid([oa]s?)\b", r"mort\1", t)
        t = re.sub(r"\babates?\b", "kill", t)
        return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "..."

    partes = [f"[KIT OFICIAL DE {c['name']} (Data Dragon {v}); para mecânica de habilidade use SÓ isto]",
              f"Passiva {c['passive']['name']}: {curto(c['passive'].get('description', ''))}"]
    for tecla, s in zip("QWER", c.get("spells", [])):
        partes.append(f"{tecla} = {s['name']}: {curto(s.get('description', ''))}")
    return " ".join(partes)


if __name__ == "__main__":
    import sys
    print(_carregar()["versao"], len(_carregar()["itens"]), "itens")
    print(fatos_da_fala(" ".join(sys.argv[1:]) or "por que é bom comprar Ubris?"))
