"""Plano de cards de item sincronizados com a fala (F2, 14/11) — SÓ PLANEJA, não renderiza nada.
Cruza as palavras da transcrição (trabalho\\<projeto>\\transcricao.json, com tempo por palavra) com os itens que o
Bruno comprou de verdade naquela partida (riot_j<n>.json/riot.json) e com as etiquetas de config\\etiquetas_itens.json.
Grava trabalho\\<projeto>\\plano_cards_item.json (arquivo novo) e imprime a lista para o Bruno CONFERIR.
Nada é inventado: cada card tem a palavra falada, o segundo exato e o trecho da frase como evidência; se o nome do item
não foi dito, NÃO há card (o que foi comprado e não foi falado aparece em "nao_falados").
Uso: .venv\\Scripts\\python.exe scripts\\plano_cards_item.py <projeto>
     .venv\\Scripts\\python.exe scripts\\plano_cards_item.py --teste
"""
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
PASTA = Path(__file__).resolve().parent.parent
TRABALHO = PASTA / "trabalho"
ETIQUETAS = PASTA / "config" / "etiquetas_itens.json"
PARADAS = {"de", "da", "do", "das", "dos", "o", "a", "os", "as", "em", "no", "na", "e", "um", "uma", "para", "com"}
LIMIAR = 0.84      # semelhança mínima entre palavra falada e palavra distintiva do item (Whisper erra nomes)
MIN_FUZZY = 6      # palavra do item com < 6 letras só casa EXATA ("mano" não pode virar "Manto", "chamar" não é "Chama")
JANELA_ALTA = (-20.0, 60.0)    # fala colada na compra (tempos da Riot calibrados): confiança "alta"
JANELA_MEDIA = (-240.0, 120.0) # "vou fechar o X" vem até ~4 min antes de a compra acontecer (luta, volta à base): "media"
COMUM_MIN = 6                  # palavra do item dita >= 6 vezes e > 3x as compras dele = palavra comum do português: não vale
JUNTAR_S = 8.0     # o mesmo item citado várias vezes em 8 s vira um card só
DUR_CARD = 3.0


def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", t)


def palavras_distintivas(nome, todos_nomes):
    """Palavras do nome com >= 5 letras, sem 'de/da/...', e que NÃO aparecem em outro item da mesma partida."""
    outros = {norm(w) for n in todos_nomes if n != nome for w in n.split()}
    return [norm(w) for w in nome.split() if len(norm(w)) >= 5 and norm(w) not in PARADAS and norm(w) not in outros]


def casa(falada, chave):
    """Palavra falada x palavra distintiva do item: exata se a do item é curta; aproximada (Whisper erra nomes) se longa."""
    if len(chave) < MIN_FUZZY:
        return 1.0 if falada == chave else 0.0
    r = difflib.SequenceMatcher(None, falada, chave).ratio()
    return r if r >= LIMIAR else 0.0


def achar(palavras, itens, compras=None):
    """palavras: [{i,f,p}]; itens: {id: {nome, etiqueta}}; compras: {id: [segundos da gravação em que foi comprado]}.
    Sem 'compras', não filtra por contexto. Com 'compras', o card só entra se a fala cair na JANELA da compra
    (confiança alta ou média); as demais menções, e as palavras comuns do português, ficam em achar.fora (para o Bruno
    ver, nunca viram card sozinhas)."""
    achar.fora = []
    nomes = [v["nome"] for v in itens.values()]
    chaves = {iid: palavras_distintivas(v["nome"], nomes) for iid, v in itens.items()}
    achados = []
    dita = {}
    for w in palavras:
        dita[norm(w["p"])] = dita.get(norm(w["p"]), 0) + 1
    for k, w in enumerate(palavras):
        pw = norm(w["p"])
        if len(pw) < 4:
            continue
        for iid, ks in chaves.items():
            for chave in ks:
                r = casa(pw, chave)
                if r:
                    a = {"t": w["i"], "item_id": iid, "item": itens[iid]["nome"], "etiqueta": itens[iid]["etiqueta"],
                         "falou": w["p"], "semelhanca": round(r, 2),
                         "frase": " ".join(x["p"] for x in palavras[max(0, k - 4):k + 5])}
                    if compras is not None:
                        dist = [w["i"] - tc for tc in compras.get(iid, [])]
                        n_compras = max(1, len(dist))
                        if dita.get(chave, 0) >= COMUM_MIN and dita[chave] > 3 * n_compras:
                            a["motivo"] = "palavra comum do português"
                            achar.fora.append(a)
                            continue
                        alta = [d for d in dist if JANELA_ALTA[0] <= d <= JANELA_ALTA[1]]
                        media = [d for d in dist if JANELA_MEDIA[0] <= d <= JANELA_MEDIA[1]]
                        if not (alta or media):
                            a["motivo"] = "longe da compra"
                            achar.fora.append(a)
                            continue
                        a["segundos_da_compra"] = round(min(alta or media, key=abs), 1)
                        a["confianca"] = "alta" if alta else "media"
                    achados.append(a)
                    break
    achados.sort(key=lambda a: a["t"])
    cards, ultimo = [], {}
    for a in achados:
        if a["item_id"] in ultimo and a["t"] - ultimo[a["item_id"]] < JUNTAR_S:
            continue
        ultimo[a["item_id"]] = a["t"]
        a["dur"] = DUR_CARD
        cards.append(a)
    return cards


def itens_da_partida(pasta):
    """(ids, compras): itens comprados/finais de TODAS as partidas do projeto (riot_j*.json, ou riot.json) e os
    segundos DA GRAVAÇÃO em que cada compra aconteceu (início do jogo na gravação + segundo de jogo da compra)."""
    import kit_hf
    ids, compras = set(), {}
    for f in sorted(pasta.glob("riot_j*.json")) or [pasta / "riot.json"]:
        r = json.loads(f.read_text(encoding="utf-8"))
        inicio = r.get("inicio_jogo_na_gravacao_s", 0.0)
        ids |= {str(i) for i in r.get("itens_finais", [])}
        for c in kit_hf.compras_limpas(r):
            ids.add(str(c["item"]))
            compras.setdefault(str(c["item"]), []).append(inicio + c["t"])
    return ids, compras


def planejar(projeto):
    pasta = TRABALHO / projeto
    et = json.loads(ETIQUETAS.read_text(encoding="utf-8"))["itens"]
    todos, compras = itens_da_partida(pasta)
    itens = {i: et[i] for i in sorted(todos) if i in et}  # só itens "a sério" (>= 300 de ouro) com etiqueta
    t = json.loads((pasta / "transcricao.json").read_text(encoding="utf-8"))
    palavras = [w for s in t["segmentos"] if not s.get("do_jogo") for w in s.get("palavras", [])]
    cards = achar(palavras, itens, compras)
    fora = list(achar.fora)
    falados = {c["item_id"] for c in cards}
    plano = {"projeto": projeto, "cards": cards, "fora_da_janela": fora,
             "nao_falados": [{"item_id": i, "item": itens[i]["nome"]} for i in sorted(itens) if i not in falados],
             "aviso": "planejamento sem render; o Bruno confere cada card antes de qualquer uso"}
    (pasta / "plano_cards_item.json").write_text(json.dumps(plano, ensure_ascii=False, indent=1), encoding="utf-8")
    return plano


def teste():
    itens = {"3089": {"nome": "Capuz da Morte de Rabadon", "etiqueta": "AP"},
             "6655": {"nome": "Eco de Luden", "etiqueta": "AP + MANA"},
             "3135": {"nome": "Cajado do Vazio", "etiqueta": "AP + PEN. MAG"}}
    falas = "eu vou fechar o Rabadom agora e depois o Luden e o Cajado ... compra o Rabadon de novo".split()
    pal = [{"i": 10 + k, "f": 10.5 + k, "p": w} for k, w in enumerate(falas)]
    cards = achar(pal, itens)
    assert [c["item_id"] for c in cards] == ["3089", "6655", "3135", "3089"], cards  # 2.º Rabadon, 12 s depois = card novo
    assert cards[0]["falou"] == "Rabadom" and cards[0]["t"] == 14
    perto = [{"i": 5, "f": 5.5, "p": "Luden"}, {"i": 9, "f": 9.5, "p": "Luden"}, {"i": 20, "f": 20.5, "p": "Luden"}]
    assert [c["t"] for c in achar(perto, itens)] == [5, 20]                    # repetido a < 8 s vira 1 card
    assert achar([{"i": 1, "f": 2, "p": "ludicrous"}], itens) == []          # parecido demais não basta
    assert palavras_distintivas("Eco de Luden", ["Eco de Luden", "Cajado do Vazio"]) == ["luden"]
    # os falsos positivos que apareceram no teste real de 10/11
    manto = {"3156": {"nome": "Manto Anula-Magia", "etiqueta": "RM"}, "4645": {"nome": "Chama Sombria", "etiqueta": "AP"}}
    assert achar([{"i": 1, "f": 2, "p": "mano,"}, {"i": 5, "f": 6, "p": "chamar"}], manto) == []   # curta: só exata
    assert [c["item_id"] for c in achar([{"i": 1, "f": 2, "p": "manto"}], manto)] == ["3156"]
    # janela da compra: com 'compras', fala longe da compra NÃO vira card
    luden = {"6655": {"nome": "Eco de Luden", "etiqueta": "AP + MANA"}}
    fala = [{"i": 100.0, "f": 100.5, "p": "Luden"}, {"i": 900.0, "f": 900.5, "p": "Luden"}]
    cards = achar(fala, luden, {"6655": [110.0]})
    assert [c["t"] for c in cards] == [100.0] and cards[0]["segundos_da_compra"] == -10.0, cards
    assert cards[0]["confianca"] == "alta"
    assert [f["t"] for f in achar.fora] == [900.0]
    cedo = achar([{"i": 100.0, "f": 100.5, "p": "Luden"}], luden, {"6655": [270.0]})   # 170 s antes da compra
    assert cedo[0]["confianca"] == "media"
    comum = [{"i": 10.0 * k, "f": 10.0 * k + 0.5, "p": "Luden"} for k in range(8)]   # dita 8x, comprada 1x = palavra comum
    assert achar(comum, luden, {"6655": [30.0]}) == [] and achar.fora[0]["motivo"] == "palavra comum do português"
    print("teste ok")


if __name__ == "__main__":
    if "--teste" in sys.argv:
        teste()
    elif len(sys.argv) > 1:
        sys.stdout.reconfigure(encoding="utf-8")
        p = planejar(sys.argv[1])
        for c in p["cards"]:
            print(f"  {c['t']:7.1f}s  {c['confianca']:<5} {c['item']:<28} [{c['etiqueta']}]  falou \"{c['falou']}\" (sim. {c['semelhanca']})  ...{c['frase']}...")
        print(f"{len(p['cards'])} cards; itens comprados e não falados: {', '.join(n['item'] for n in p['nao_falados']) or '-'}")
    else:
        print(__doc__)
