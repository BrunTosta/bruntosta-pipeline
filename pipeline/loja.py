"""loja.py — dados REAIS da loja do LoL (Data Dragon pt_BR) para o coach sugerir compras que fazem sentido.

Problema que resolve (Bruno, 08/11): o locutor mandava "fechar já" um item sem ouro para isso e inventava itens.
Agora o coach recebe, de cada item candidato: preço total, quanto falta (descontando componentes que ele já tem)
e o que dá para comprar AGORA com o ouro atual (o item inteiro ou o componente mais caro que cabe).
Candidatos = itens finais da Summoner's Rift com o perfil do campeão (tags do Data Dragon) + situação dos inimigos.
"""
import json
import urllib.request
from collections import Counter
from pathlib import Path

PASTA = Path(__file__).resolve().parent
CACHE = PASTA / "recursos" / "ddragon"
DD = "https://ddragon.leagueoflegends.com"

PERFIL = {"Mage": ["SpellDamage"], "Marksman": ["CriticalStrike", "AttackSpeed", "Damage"],
          "Assassin": ["Damage", "ArmorPenetration"], "Fighter": ["Damage", "Health"],
          "Tank": ["Health", "Armor", "SpellBlock"], "Support": ["Mana", "ManaRegen", "Health"]}

_itens: dict | None = None
_campeoes: dict | None = None


def _carregar():
    global _itens, _campeoes
    if _itens is not None:
        return
    _itens, _campeoes = {}, {}
    try:
        versao = json.loads(urllib.request.urlopen(f"{DD}/api/versions.json", timeout=8).read())[0]
    except Exception:
        versoes = [p.name for p in CACHE.glob("*") if p.is_dir() and p.name[:1].isdigit()]
        versao = max(versoes, key=lambda v: [int(x) for x in v.split(".")]) if versoes else None
    if not versao:
        return

    def j(nome):
        arq = CACHE / versao / f"{nome}.json"
        if not arq.exists():
            arq.parent.mkdir(parents=True, exist_ok=True)
            req = urllib.request.Request(f"{DD}/cdn/{versao}/data/pt_BR/{nome}.json",
                                         headers={"User-Agent": "bruntosta-pipeline/1.0"})
            arq.write_bytes(urllib.request.urlopen(req, timeout=20).read())
        return json.loads(arq.read_text(encoding="utf-8"))["data"]

    try:
        _itens = j("item")
        _campeoes = {c["name"].lower(): c for c in j("champion").values()}
    except Exception as e:
        print(f"⚠️ Loja: não consegui ler o Data Dragon ({e})", flush=True)


def _final_de_sr(iid: str, d: dict) -> bool:
    t = d.get("tags", [])
    return (d.get("maps", {}).get("11") and d.get("gold", {}).get("purchasable") and not d.get("into")
            and d.get("gold", {}).get("total", 0) >= 2200 and d.get("inStore", True) is not False
            and not d.get("requiredChampion") and not d.get("requiredAlly") and len(iid) <= 4
            and "Consumable" not in t and "Trinket" not in t)


def sugestoes(campeao: str, meus_itens: list, ouro: float, inimigos: list) -> str:
    """meus_itens / inimigos[*]['items']: listas de itens da API ao vivo (com itemID)."""
    _carregar()
    if not _itens:
        return ""
    ouro = int(ouro or 0)
    tags_campeao = (_campeoes.get((campeao or "").lower()) or {}).get("tags", ["Mage"])[:1]  # só a função principal
    alvo = {t for tag in tags_campeao for t in PERFIL.get(tag, [])}
    tenho = Counter()
    for item in meus_itens:
        iid = str(item.get("itemID"))
        tenho[iid] += max(1, int(item.get("count", 1) or 1))
    # situação dos inimigos (pelos itens que eles têm)
    tags_inim = [t for p in inimigos for i in p.get("items", []) for t in _itens.get(str(i.get("itemID")), {}).get("tags", [])]
    mr, armadura, vida = tags_inim.count("SpellBlock"), tags_inim.count("Armor"), tags_inim.count("Health")
    perigo_ad = sum(1 for p in inimigos if (p.get("scores", {}).get("kills", 0) - p.get("scores", {}).get("deaths", 0)) >= 3
                    and "Mage" not in (_campeoes.get(p.get("championName", "").lower()) or {}).get("tags", []))

    candidatos = []
    for iid, d in _itens.items():
        if not _final_de_sr(iid, d) or tenho[iid] or "Boots" in d.get("tags", []):
            continue
        tags = set(d.get("tags", []))
        nota = len(tags & alvo) * 2
        if not nota:
            continue
        if "Mage" in tags_campeao:  # tira itens de suporte/encantador (pouco Poder de Habilidade)
            ap = d.get("stats", {}).get("FlatMagicDamageMod", 0)
            if ap < 60:
                continue
            nota += ap / 30
        if mr >= 2 and tags & {"MagicPenetration"}:
            nota += 3
        if armadura >= 2 and tags & {"ArmorPenetration"}:
            nota += 3
        if vida >= 3 and tags & {"MagicPenetration", "ArmorPenetration"}:
            nota += 1
        if perigo_ad and "Armor" in tags:
            nota += 2
        candidatos.append((nota, iid, d))
    candidatos.sort(key=lambda c: (-c[0], c[2]["gold"]["total"]))

    linhas = []
    sem_botas = not any(qtd and "Boots" in _itens.get(i, {}).get("tags", []) for i, qtd in tenho.items())
    if sem_botas:
        botas = [(iid, d) for iid, d in _itens.items() if "Boots" in d.get("tags", []) and d.get("gold", {}).get("total", 0) > 300
                 and d.get("maps", {}).get("11") and d.get("gold", {}).get("purchasable") and len(iid) <= 4
                 and set(d.get("tags", [])) & (alvo | {"MagicPenetration", "AttackSpeed"}) and not d.get("into")]
        botas.sort(key=lambda b: -len(set(b[1].get("tags", [])) & alvo))
        for iid, d in botas[:1]:
            linhas.append(f"{d['name']} (botas, {d['gold']['total']})")
    for _, iid, d in candidatos[:7]:
        comps = Counter(str(c) for c in d.get("from", []))
        ja = 0
        faltantes = Counter()
        for c, qtd in comps.items():
            usados = min(qtd, tenho[c])
            ja += usados * _itens.get(c, {}).get("gold", {}).get("total", 0)
            if qtd > usados:
                faltantes[c] = qtd - usados
        falta = d["gold"]["total"] - ja
        if falta <= ouro:
            agora = "DÁ para fechar agora"
        else:
            cabem = [(_itens[c]["gold"]["total"], _itens[c]["name"]) for c, qtd in faltantes.items()
                     for _ in range(qtd) if c in _itens and _itens[c]["gold"]["total"] <= ouro]
            agora = f"agora só dá o componente {max(cabem)[1]} ({max(cabem)[0]})" if cabem else "ainda não dá nenhum componente"
        dica = d.get("plaintext") or ", ".join(sorted(d.get("tags", []))[:2])
        linhas.append(f"{d['name']} (total {d['gold']['total']}, falta {falta}; {agora}; {dica})")
    situacao = []
    if mr >= 2:
        situacao.append(f"inimigos com {mr} itens de resistência mágica")
    if armadura >= 2:
        situacao.append(f"inimigos com {armadura} itens de armadura")
    if perigo_ad:
        situacao.append("tem inimigo físico forte")
    return (f"[LOJA ouro agora {ouro} | " + ("; ".join(situacao) + " | " if situacao else "")
            + "opções reais: " + " / ".join(linhas) + "]")
