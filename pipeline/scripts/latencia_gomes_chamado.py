r"""Gomes chamado pelo nome: quanto ele demora e se a Rita (geração muda) estava no meio — antes x depois da correção de 21/11.

Uso:  .venv\Scripts\python.exe -X utf8 scripts\latencia_gomes_chamado.py            (todos os registros)
      .venv\Scripts\python.exe -X utf8 scripts\latencia_gomes_chamado.py 20261122   (só os desse dia)
Referência (18–19/11, antes da correção, 38 chamadas): pedido → 1º som mediana 2,00 s; com a Rita gerando no meio
mediana 4,32 s (16) x sem 1,09 s (22); fala fechada → 1º som mediana 2,65 s.
Também conta falas por cima (Rita e Gomes tocando ao mesmo tempo) e respostas do Gomes que nunca tocaram.
"""
import glob
import json
import statistics as st
import sys
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "trabalho" / "coach_lol" / "eventos"
T = lambda e: datetime.fromisoformat(e["hora"]).timestamp()  # noqa: E731


def linha(nome, v):
    v = sorted(v)
    print(f"  {nome:<58} n={len(v):<4}" + (f" mediana {st.median(v):.2f} s  p90 {v[int(.9 * (len(v) - 1))]:.2f} s  máx {v[-1]:.2f} s"
                                         if v else " sem dados"))


def main(filtro=""):
    pedido, fala, com, sem, sem_som = [], [], [], [], 0
    for f in sorted(glob.glob(str(PASTA / f"eventos_{filtro}*.jsonl"))):
        E = [json.loads(l) for l in open(f, encoding="utf-8")]
        mic = None
        for i, e in enumerate(E):
            if e.get("tipo") == "microfone" and e.get("chamou") == "gomes":
                mic = T(e)
            if not (e.get("tipo") == "enviado" and e.get("para") == "gomes"
                    and str(e.get("texto", "")).startswith("Responda: o jogador falou com você")):
                continue
            t0, rita, achou = T(e), False, False
            for x in E[i + 1:]:
                if T(x) - t0 > 30:
                    break
                if x.get("tipo") == "resposta" and x.get("de") == "rita":
                    rita = True
                if x.get("tipo") == "gomes_comecou":
                    d = T(x) - t0
                    pedido.append(d)
                    (com if rita else sem).append(d)
                    if mic and 0 < T(x) - mic < 30:
                        fala.append(T(x) - mic)
                    achou = True
                    break
            sem_som += not achou
    print(f"Registros: {PASTA} ({filtro or 'todos'})")
    linha("Gomes chamado: pedido entregue -> 1º som", pedido)
    linha("Gomes chamado: fala do Bruno fechada -> 1º som", fala)
    linha("  com a Rita gerando (resposta descartada) no meio", com)
    linha("  sem a Rita gerar nada", sem)
    print(f"  chamadas ao Gomes sem som em 30 s: {sem_som}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1] if len(sys.argv) > 1 else "")
