"""Trava "o que eu tirei" (Bruno 14/12: "para de tomar decisões por mim; pergunte se quiser tirar algum elemento").

Todo motor de render chama `checar(itens, saida)` ANTES de renderizar, com a lista de elementos que vai tirar/borrar/
esconder da tela (ex.: "borrar QR do LivePix"). Cada item precisa estar aprovado pelo Bruno em
config/elementos_aprovados.json  ({"item": "citação do Bruno + data"}); senão o render PARA e mostra a pergunta a fazer.
Também grava <saida>/TIREI.json, que a prévia mostra no bloco "O que eu tirei".
Censura já escrita pelo Bruno (empresa, linhas de ônibus, insulto racista/xenofóbico, falas com "amor") entra com
`regra=True`: não trava, mas aparece na lista."""
import json, sys
from pathlib import Path
P = Path(__file__).resolve().parents[1]
APROV = P / "config" / "elementos_aprovados.json"


def aprovados():
    return json.loads(APROV.read_text(encoding="utf-8")) if APROV.exists() else {}


def checar(itens, saida, quem="Claude"):
    """itens: lista de dicts {"item": texto curto, "onde": minuto/região, "motivo": por quê, "regra": bool}."""
    ok = aprovados(); faltam = [i for i in itens if not i.get("regra") and i["item"] not in ok]
    reg = [dict(i, aprovado=ok.get(i["item"], "regra já escrita do Bruno" if i.get("regra") else None), quem=quem) for i in itens]
    Path(saida).mkdir(parents=True, exist_ok=True)
    (Path(saida) / "TIREI.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8")
    if faltam:
        print("\nTRAVA: render parado. Pergunte ao Bruno ANTES (uma linha cada, com o motivo):", file=sys.stderr)
        for i in faltam:
            print(f"  - Posso {i['item']} ({i.get('onde', '')})? Motivo: {i.get('motivo', '')}", file=sys.stderr)
        print(f"Se ele disser sim, registre em {APROV} com a citação e a data.", file=sys.stderr)
        raise SystemExit(3)
    return reg
