"""Etiquetas de até 2 palavras para os cards de item (F2, 14/11) — ex.: Eco de Luden -> "AP + MANA".
SOMA ao pipeline: não altera nada existente. Só LÊ recursos\\ddragon\\<versão>\\item.json (nomes PT-BR do Data Dragon) e
grava config\\etiquetas_itens.json (novo).
Como é feito (sem inventar): o próprio texto de status do item no Data Dragon ("130 de Poder de Habilidade",
"600 de Mana"...) é lido na ordem em que a Riot o lista, e os 2 primeiros viram a etiqueta. Etiquetas conceituais
("VIDA = AP", "HIT = VIDA") NÃO são geradas aqui: só entram em config\\etiquetas_itens_curadas.json, escritas e
APROVADAS pelo Bruno (origem "curada"). A curada sempre vence a automática.
Uso: .venv\\Scripts\\python.exe scripts\\etiquetas_itens.py            (gera config\\etiquetas_itens.json)
     .venv\\Scripts\\python.exe scripts\\etiquetas_itens.py --teste     (testes do leitor de status)
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent
DDRAGON = PASTA / "recursos" / "ddragon"
SAIDA = PASTA / "config" / "etiquetas_itens.json"
CURADAS = PASTA / "config" / "etiquetas_itens_curadas.json"

# nome do status no Data Dragon (sem acentos, minúsculo) -> etiqueta curta
CURTO = {
    "poder de habilidade": "AP", "dano de ataque": "AD", "mana": "MANA", "vida": "VIDA", "armadura": "ARMADURA",
    "resistencia magica": "RM", "aceleracao de habilidade": "CDR", "velocidade de ataque": "VEL. ATQ",
    "chance de acerto critico": "CRIT", "velocidade de movimento": "VEL. MOV", "penetracao magica": "PEN. MAG",
    "penetracao de armadura": "PEN. ARM", "letalidade": "LETAL.", "roubo de vida": "ROUBO VIDA",
    "regeneracao de vida base": "REGEN VIDA", "regeneracao de mana base": "REGEN MANA", "tenacidade": "TENACIDADE",
    "cura e escudo": "CURA+ESCUDO", "vampirismo pleno": "VAMPIRISMO", "dano de ataque de acerto critico": "DANO CRIT",
}


def sem_acentos(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def versao_mais_nova():
    return max((p for p in DDRAGON.iterdir() if (p / "item.json").exists()), key=lambda p: [int(x) for x in p.name.split(".")])


def status_do_item(descricao):
    """'<mainText><stats><attention>130</attention> de Poder de Habilidade<br>...</stats>...' -> ['Poder de Habilidade', ...]
    Só o bloco <stats>, na ordem da Riot; remove o número e o 'de'/'%'."""
    m = re.search(r"<stats>(.*?)</stats>", descricao, re.S)
    if not m:
        return []
    saida = []
    for linha in re.split(r"<br\s*/?>", m.group(1)):
        txt = re.sub(r"<[^>]+>", " ", linha)
        txt = re.sub(r"\s+", " ", txt).strip()
        txt = re.sub(r"^[+\-]?\s*[\d.,]+\s*%?\s*(de\s+)?", "", txt).strip()
        if txt:
            saida.append(txt)
    return saida


def curto(nome_status):
    k = sem_acentos(nome_status).strip()
    if k in CURTO:
        return CURTO[k]
    return k.split()[0].upper()[:10] if k else ""


def etiqueta(descricao):
    partes, vistos = [], set()
    for s in status_do_item(descricao):
        c = curto(s)
        if c and c not in vistos:
            vistos.add(c)
            partes.append(c)
    return " + ".join(partes[:2]), status_do_item(descricao)


def gerar():
    v = versao_mais_nova()
    itens = json.loads((v / "item.json").read_text(encoding="utf-8"))["data"]
    curadas = json.loads(CURADAS.read_text(encoding="utf-8")) if CURADAS.exists() else {}
    saida = {"_versao": v.name, "_aviso": "etiquetas 'auto' vêm do texto de status do Data Dragon; 'curada' vem do Bruno",
             "itens": {}}
    for iid, it in itens.items():
        g = it.get("gold", {})
        if not g.get("purchasable") or g.get("total", 0) < 300 or {"Consumable", "Trinket"} & set(it.get("tags", [])):
            continue
        et, st = etiqueta(it.get("description", ""))
        if not et and iid not in curadas:
            continue
        entrada = {"nome": it["name"], "etiqueta": et, "status": st, "origem": "auto"}
        if iid in curadas:
            entrada.update(etiqueta=curadas[iid]["etiqueta"], origem="curada")
        saida["itens"][iid] = entrada
    SAIDA.write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
    return saida


def teste():
    d = "<mainText><stats><attention>130</attention> de Poder de Habilidade<br><attention>600</attention> de Mana<br><attention>10</attention> de Aceleração de Habilidade</stats><br><br><passive>Eco</passive></mainText>"
    assert status_do_item(d) == ["Poder de Habilidade", "Mana", "Aceleração de Habilidade"], status_do_item(d)
    assert etiqueta(d)[0] == "AP + MANA"
    d2 = "<mainText><stats><attention>40</attention>% de Penetração Mágica</stats></mainText>"
    assert etiqueta(d2)[0] == "PEN. MAG", etiqueta(d2)
    d3 = "<mainText><stats><attention>25</attention> de Velocidade de Movimento</stats></mainText>"
    assert etiqueta(d3)[0] == "VEL. MOV"
    assert etiqueta("<mainText>sem status</mainText>")[0] == ""
    print("teste ok")


if __name__ == "__main__":
    if "--teste" in sys.argv:
        teste()
    else:
        r = gerar()
        print(f"{len(r['itens'])} itens com etiqueta (Data Dragon {r['_versao']}) -> {SAIDA.name}")
