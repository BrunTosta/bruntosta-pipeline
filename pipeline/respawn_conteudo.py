"""respawn_conteudo.py — o que a Rita e o Gomes podem falar enquanto o Bruno espera renascer (21/11, EXPERIMENTO).

Ligar ao vivo:  config/comandos_live.json  "ao_morrer": "rodizio"   (ou "!morte rodizio" no chat por um moderador)
Voltar:         "ao_morrer": "alternar"   (piada/curiosidade de antes — o padrão continua esse)

Rodízio: curiosidade OFICIAL → Hora do Inglês → análise da morte → piada, com estas travas:
  - só quando o respawn ainda tem ≥ 14 s (Hora do Inglês, que tem duas falas) ou ≥ 10 s (o resto);
  - pula ~1 em cada 3 mortes de propósito (não falar em todo respawn) e no máximo 1 fala a cada 90 s (trava de antes);
  - nada se repete: o que já saiu fica em trabalho/coach_lol/respawn_usados.json (últimos 60).
Fontes (nada de memória do modelo):
  - curiosidade = Data Dragon da Riot em pt_BR (título, história oficial, nomes das habilidades, alcance) — recursos/ddragon;
  - Hora do Inglês = config/hora_ingles.json (lista revisada; o coach não inventa expressão fora dela).
O mesmo banco serve à edição (scripts/experimentos/narrativa_poc_2026-11-21.py).
"""
import json
import random
import re
import time
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DD = AQUI / "recursos" / "ddragon"
BANCO = AQUI / "config" / "hora_ingles.json"
USADOS = AQUI / "trabalho" / "coach_lol" / "respawn_usados.json"
RODIZIO = ["curiosidade", "ingles", "analise", "piada"]
PULAR = 0.33


def versao():
    vs = sorted((p.name for p in DD.iterdir() if p.is_dir() and re.match(r"^\d+\.\d+\.\d+$", p.name)),
                key=lambda v: [int(x) for x in v.split(".")])
    return vs[-1]


def campeao(cid):
    """Arquivo completo do campeão (história, habilidades, dicas) — baixa do Data Dragon oficial uma vez e guarda."""
    v = versao()
    arq = DD / v / "champion" / f"{cid}.json"
    if not arq.exists():
        arq.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://ddragon.leagueoflegends.com/cdn/{v}/data/pt_BR/champion/{cid}.json"
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "bruntosta-pipeline"}), timeout=20) as r:
            arq.write_bytes(r.read())
    return json.loads(arq.read_text(encoding="utf-8"))["data"][cid], v


def _id(nome):
    """'Miss Fortune' / 'MissFortune' / 'Kai'Sa' → id do Data Dragon."""
    base = json.loads((DD / versao() / "champion.json").read_text(encoding="utf-8"))["data"]
    alvo = re.sub(r"[^a-z]", "", (nome or "").lower())
    for cid, c in base.items():
        if re.sub(r"[^a-z]", "", cid.lower()) == alvo or re.sub(r"[^a-z]", "", c["name"].lower()) == alvo:
            return cid
    return None


def fatos_campeao(nome, adversario=None):
    """Lista de fatos curtos, cada um com id estável e a FONTE (Data Dragon + versão)."""
    cid = _id(nome)
    if not cid:
        return []
    c, v = campeao(cid)
    fonte = f"Data Dragon {v}"
    lore = re.sub(r"<[^>]+>", "", c.get("lore", ""))
    frases = [f.strip() for f in re.split(r"(?<=[.!?])\s+", lore) if 60 < len(f.strip()) < 260 and not f.strip().endswith("...")]
    fx = [{"id": f"{cid}:titulo", "texto": f"O título oficial de {c["name"]} é \"{c['title']}\".", "fonte": fonte}]
    fx += [{"id": f"{cid}:lore{i}", "texto": f"Da história oficial: {f}", "fonte": fonte} for i, f in enumerate(frases[:4])]
    fx.append({"id": f"{cid}:passiva", "texto": f"A passiva de {c["name"]} se chama \"{c['passive']['name']}\".", "fonte": fonte})
    for tecla, s in zip("QWER", c.get("spells", [])):
        fx.append({"id": f"{cid}:{tecla}", "texto": f"O {tecla} de {c["name"]} se chama \"{s['name']}\".", "fonte": fonte})
    if adversario and (aid := _id(adversario)):
        a, _ = campeao(aid)
        r1, r2 = c["stats"]["attackrange"], a["stats"]["attackrange"]
        if r1 != r2:
            quem = c["name"] if r1 > r2 else a["name"]
            fx.append({"id": f"{cid}:alcance:{aid}", "fonte": fonte,
                       "texto": f"Alcance de ataque: {c['name']} {r1:g}, {a['name']} {r2:g} — quem tem mais alcance é {quem}."})
    return fx


def banco_ingles():
    return json.loads(BANCO.read_text(encoding="utf-8"))["itens"]


def _usados():
    try:
        return json.loads(USADOS.read_text(encoding="utf-8"))
    except Exception:
        return []


def marcar(chave):
    u = [x for x in _usados() if x != chave] + [chave]
    USADOS.parent.mkdir(parents=True, exist_ok=True)
    USADOS.write_text(json.dumps(u[-60:], ensure_ascii=False), encoding="utf-8")


def escolher_ingles(contexto="morte", rnd=random):
    u = set(_usados())
    cand = [x for x in banco_ingles() if f"en:{x['id']}" not in u]
    pref = [x for x in cand if contexto in x["contextos"]] or cand or banco_ingles()
    return rnd.choice(pref)


def escolher_curiosidade(nome, adversario=None, rnd=random):
    u = set(_usados())
    fx = [f for f in fatos_campeao(nome, adversario) if f["id"] not in u]
    return rnd.choice(fx) if fx else None


def proximo_tipo(estado, respawn_s, rnd=random):
    """estado = {"i": índice do rodízio}. Devolve o tipo ou None (pular)."""
    if respawn_s < 10 or rnd.random() < PULAR:
        return None
    for _ in range(len(RODIZIO)):
        tipo = RODIZIO[estado.get("i", 0) % len(RODIZIO)]
        estado["i"] = estado.get("i", 0) + 1
        if tipo == "ingles" and respawn_s < 14:
            continue
        return tipo
    return None


# ------------------------------------------------------------------ pedidos para o coach ao vivo (texto que vai para o modelo)
REGRA = ("Use SÓ a informação abaixo; não acrescente número, nome ou fato que não esteja aqui. Português do Brasil, "
         "do seu jeito (personalidade de sempre), no máximo 25 palavras.")


def pedido_curiosidade(fato, champ):
    return (f"[MORTE DO BRUNO | CURIOSIDADE OFICIAL] Ele está esperando renascer. Conte esta curiosidade sobre {champ} "
            f"de um jeito leve, como quem puxa assunto. {REGRA} FATO ({fato['fonte']}): {fato['texto']}")


def pedidos_ingles(item):
    """(pedido para quem pergunta, pedido para quem responde) — formato pedido pelo Bruno em 21/11."""
    a = (f"[MORTE DO BRUNO | HORA DO INGLÊS] Diga exatamente, animado(a), do seu jeito: \"Hora do inglês! Sabe o que "
         f"significa '{item['en']}'?\" e PARE (não responda você mesmo).")
    b = (f"[HORA DO INGLÊS | RESPOSTA] Responda em UMA fala curta: a tradução \"{item['pt']}\" e quando usar ({item['quando']}). "
         "Se combinar com o que acabou de acontecer na partida (só fato real), faça uma piada leve com isso. Pronuncie a "
         f"expressão em inglês certinho: '{item['en']}'. No máximo 30 palavras.")
    return a, b


def pedido_analise(resumo):
    return ("[MORTE DO BRUNO | ANÁLISE] Em UMA frase curta, diga o que levou à morte e o que fazer quando renascer, usando "
            f"SÓ os dados reais abaixo (se não der pra saber o motivo, fale só do próximo passo). Sem repetir quem matou. "
            f"Dados: {resumo}")


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    ch, adv = (sys.argv[1:3] + [None, None])[:2]
    for f in fatos_campeao(ch or "MissFortune", adv):
        print("-", f["id"], "|", f["texto"])
    it = escolher_ingles()
    print("\nInglês:", it["en"], "=", it["pt"], "—", it["quando"])
    est = {}
    print("rodízio (respawn 20 s):", [proximo_tipo(est, 20, random.Random(k)) for k in range(8)])
