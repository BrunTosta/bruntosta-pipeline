"""ver_conversa.py — a conversa da Rita e do Gomes em texto legível (06/12, Bruno: "quero ver o log da Rita e do Gomes").

O AI Studio não mostra as sessões de voz (Live); o coach grava tudo em trabalho/coach_lol/eventos/*.jsonl.
Este script vira isso em uma conversa: o que o Bruno falou, o que cada um respondeu (e se tocou ou foi cortado),
mensagens do chat do YouTube, kills/mortes; no topo, o resumo de uso (conexões, quedas, segundos de fala).

  .venv\\Scripts\\python.exe -X utf8 scripts\\ver_conversa.py                 (sessão mais recente)
  .venv\\Scripts\\python.exe -X utf8 scripts\\ver_conversa.py 20261205_154751 (uma sessão específica)
Saída: relatorios/conversa_<sessão>.txt
"""
import json
import sys
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
EVENTOS = AQUI / "trabalho" / "coach_lol" / "eventos"


def main():
    if len(sys.argv) > 1:
        arq = EVENTOS / f"eventos_{sys.argv[1]}.jsonl"
    else:
        arq = max(EVENTOS.glob("eventos_*.jsonl"), key=lambda p: p.stat().st_mtime)
    ev = [json.loads(l) for l in arq.read_text(encoding="utf-8").splitlines() if l.strip()]
    tipos = Counter(e["tipo"] for e in ev)
    respostas = [e for e in ev if e["tipo"] == "resposta"]
    tocou = Counter(e["de"] for e in respostas if e.get("tocou"))
    nao = Counter(e["de"] for e in respostas if not e.get("tocou"))
    quedas = Counter((e.get("erro") or "")[:60] for e in ev if e["tipo"] == "queda")
    linhas = [f"Sessão {arq.stem.replace('eventos_', '')}: {ev[0]['hora'][:19]} até {ev[-1]['hora'][:19]}", "",
              "RESUMO DE USO",
              f"  conexões abertas com o Google: {tipos['conexao']}   quedas: {tipos['queda']}",
              f"  falas do Bruno ouvidas: {sum(1 for e in ev if e['tipo'] == 'microfone' and 'ouvido_por' in e)}",
              f"  respostas que TOCARAM:  Rita {tocou['rita']}  |  Gomes {tocou['gomes']}",
              f"  respostas que NÃO tocaram (cortadas/caladas/descartadas): Rita {nao['rita']}  |  Gomes {nao['gomes']}",
              f"  mensagens enviadas a eles (contexto, fatos, chat): {tipos['enviado']}",
              f"  chat do YouTube recebido: {tipos['chat_recebido']}   respondido: {tipos['chat_respondido']}"]
    if quedas:
        linhas.append("  motivos das quedas:")
        linhas += [f"    {n}x {m}" for m, n in quedas.most_common(5)]
    linhas += ["", "CONVERSA", ""]
    for e in ev:
        h, t = e["hora"][11:19], e["tipo"]
        if t == "microfone" and "ouvido_por" in e:
            linhas.append(f"{h}  BRUNO: {e['texto']}")
        elif t == "resposta":
            quem = e["de"].upper()
            marca = "" if e.get("tocou") else f"   [não tocou: {e.get('motivo') or '?'}]"
            linhas.append(f"{h}  {quem}: {e.get('texto', '')}{marca}")
        elif t == "chat_recebido":
            linhas.append(f"{h}  CHAT YT {e.get('autor')}: {e.get('texto')}")
        elif t == "enviado" and (e.get("texto") or "").startswith("emoção"):
            linhas.append(f"{h}  [jogo] {e['texto'].split(': ', 1)[-1][:120]}")
        elif t in ("queda", "conexao"):
            linhas.append(f"{h}  [{t} {e.get('quem')}] {(e.get('erro') or e.get('modelo') or '')[:80]}")
    saida = AQUI / "relatorios" / f"conversa_{arq.stem.replace('eventos_', '')}.txt"
    saida.parent.mkdir(exist_ok=True)
    saida.write_text("\n".join(linhas), encoding="utf-8")
    print("\n".join(linhas[:14]))
    print(f"\n-> {saida}")


if __name__ == "__main__":
    main()
