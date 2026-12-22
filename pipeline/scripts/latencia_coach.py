r"""Relatório de latência e de uso de dados oficiais da Rita e do Gomes, a partir de trabalho/coach_lol/eventos/*.jsonl (21/11).

Uso:  .venv\Scripts\python.exe -X utf8 scripts\latencia_coach.py              (todos os registros)
      .venv\Scripts\python.exe -X utf8 scripts\latencia_coach.py 20261121     (só os de um dia)

Medidas (as marcadas * só existem a partir de 21/11):
  * Rita: fim da fala do Bruno (último trecho transcrito) -> primeiro som da Rita
  * Gomes: fim da fala do Bruno -> primeiro som do Gomes
    Gomes: pedido entregue -> primeiro som (geração + espera do "chão livre")
    Ferramentas: chamada -> fim da resposta falada
  * Fatos oficiais enviados (itens/campeões citados)
"""
import glob
import json
import statistics as st
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "trabalho" / "coach_lol" / "eventos"


def t(e):
    return datetime.fromisoformat(e["hora"]).timestamp()


def linha(nome, v):
    if not v:
        print(f"  {nome:<52} sem dados")
        return
    v = sorted(v)
    print(f"  {nome:<52} n={len(v):<4} mediana {st.median(v):5.2f} s   p90 {v[int(len(v) * 0.9)]:5.2f} s")


def main(filtro=""):
    med = defaultdict(list)
    fatos = defaultdict(int)
    for f in sorted(glob.glob(str(PASTA / f"eventos_{filtro}*.jsonl"))):
        ev = []
        for l in open(f, encoding="utf-8"):
            try:
                ev.append(json.loads(l))
            except Exception:
                pass
        for i, e in enumerate(ev):
            tp = e.get("tipo")
            if tp == "rita_comecou":
                med["Rita: fim da fala do Bruno -> 1º som*"].append(e["desde_fala_bruno"])
            elif tp == "gomes_comecou":
                med["Gomes: pedido -> 1º som"].append(e["segundos"])
                if "desde_fala_bruno" in e and e["desde_fala_bruno"] < 30:
                    med["Gomes: fim da fala do Bruno -> 1º som*"].append(e["desde_fala_bruno"])
            elif tp == "ferramenta":
                for x in ev[i + 1:i + 30]:
                    if x.get("tipo") == "resposta":
                        med[f"Ferramenta {e.get('nome')}: chamada -> fim da fala"].append(t(x) - t(e))
                        break
            elif tp == "fatos_lol":
                fatos[e.get("para", "?")] += 1
    print(f"Registros: {PASTA} ({filtro or 'todos'})")
    for k in sorted(med):
        linha(k, med[k])
    print("  Fatos oficiais enviados*:", dict(fatos) or "nenhum")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
