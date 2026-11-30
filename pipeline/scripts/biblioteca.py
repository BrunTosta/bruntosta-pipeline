"""Consulta da biblioteca de referências e técnicas (F0, 14/11) — SÓ LEITURA dos JSON em referencias\\biblioteca\\.
Uso:
  .venv\\Scripts\\python.exe scripts\\biblioteca.py validar                      (confere ids, status e referências cruzadas)
  .venv\\Scripts\\python.exe scripts\\biblioteca.py consultar [--status hipotese] [--familia humor] [--custo baixo]
                                                            [--risco verde] [--bruno]
  .venv\\Scripts\\python.exe scripts\\biblioteca.py indice                       (escreve referencias\\biblioteca\\INDICE.md)
O motor editorial usa a mesma função consultar() para escolher técnicas por condição.
"""
import json
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent
BIB = PASTA / "referencias" / "biblioteca"
STATUS = {"verificada", "hipotese", "inadequada"}
FAMILIAS = {"humor", "cinematografico", "experimento"}


def carregar():
    refs = json.loads((BIB / "refs.json").read_text(encoding="utf-8"))["refs"]
    tec = json.loads((BIB / "tecnicas.json").read_text(encoding="utf-8"))["tecnicas"]
    return refs, tec


def validar(refs, tec):
    erros = []
    ids = [t["id"] for t in tec]
    if len(ids) != len(set(ids)):
        erros.append("ids de técnica repetidos")
    for t in tec:
        if t.get("status") not in STATUS:
            erros.append(f"{t['id']}: status inválido {t.get('status')!r}")
        if not t.get("evidencia"):
            erros.append(f"{t['id']}: sem evidência")
        if set(t.get("familia", [])) - FAMILIAS:
            erros.append(f"{t['id']}: família inválida")
        if t.get("status") == "verificada" and not any(e["tipo"] in ("teste_do_canal", "decisao_do_bruno") for e in t["evidencia"]):
            erros.append(f"{t['id']}: 'verificada' sem teste do canal nem decisão do Bruno (views não bastam)")
    for r in refs:
        if r["uso"].get("baixar_arquivo"):
            erros.append(f"{r['id']}: baixar_arquivo=true (proibido sem autorização)")
        for o in r["obs"]:
            if o["tecnica"] not in ids:
                erros.append(f"{r['id']}: obs aponta técnica inexistente {o['tecnica']}")
    usadas = {o["tecnica"] for r in refs for o in r["obs"]}
    for t in tec:
        if t["id"] not in usadas and t["status"] != "verificada":
            erros.append(f"{t['id']}: técnica sem nenhuma referência (órfã)")
    return erros


def consultar(tec, status=None, familia=None, custo=None, risco=None, bruno=False):
    saida = []
    for t in tec:
        if status and t["status"] != status:
            continue
        if familia and familia not in t.get("familia", []):
            continue
        if custo and t.get("custo") != custo:
            continue
        if risco and not t.get("risco_direitos", "").startswith(risco):
            continue
        if bruno and not t.get("prioridade_bruno"):
            continue
        saida.append(t)
    return sorted(saida, key=lambda t: (t.get("prioridade", 9), t["id"]))


def indice(refs, tec):
    L = ["# Biblioteca audiovisual — índice (gerado por scripts/biblioteca.py; não editar à mão)", "",
         "Fonte: relatório Gemini Missão 2 + testes do canal. **Views são contexto, não prova.** Confiança 'media' = descrito pelo "
         "Gemini, ainda não conferido por mim nem pelo Bruno.", "", "## Referências", "",
         "| id | criador | formato | família | confiança | link |", "|---|---|---|---|---|---|"]
    for r in refs:
        L.append(f"| {r['id']}{' ★' if r['prioridade_bruno'] else ''} | {r['criador']} | {r['formato']} {r['duracao']} | {r['familia']} | {r['conf_geral']} | {r['url']} |")
    L += ["", "★ = referência que o Bruno destacou (visuais do Martinys).", "", "## Técnicas", "",
          "| prio | id | status | custo | risco de direitos | famílias | reaproveita |", "|---|---|---|---|---|---|---|"]
    for t in sorted(tec, key=lambda t: (t.get("prioridade", 9), t["id"])):
        L.append(f"| {t.get('prioridade', '-')} | {t['id']}{' ★' if t.get('prioridade_bruno') else ''} | {t['status']} | {t.get('custo', '-')} | "
                 f"{t.get('risco_direitos', '-')} | {', '.join(t.get('familia', []))} | {t.get('reusa', '-')} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    refs, tec = carregar()
    if not a or a[0] == "validar":
        e = validar(refs, tec)
        print("biblioteca ok:" if not e else "PROBLEMAS:", f"{len(refs)} referências, {len(tec)} técnicas")
        for x in e:
            print("  -", x)
        sys.exit(1 if e else 0)
    elif a[0] == "indice":
        (BIB / "INDICE.md").write_text(indice(refs, tec), encoding="utf-8")
        print("escrito", BIB / "INDICE.md")
    elif a[0] == "consultar":
        kw = {}
        for i, x in enumerate(a):
            if x in ("--status", "--familia", "--custo", "--risco"):
                kw[x[2:]] = a[i + 1]
        for t in consultar(tec, bruno="--bruno" in a, **kw):
            print(f"{t.get('prioridade', '-')}  {t['id']:<28} {t['status']:<9} custo={t.get('custo', '-'):<6} risco={t.get('risco_direitos', '-')[:22]}")
