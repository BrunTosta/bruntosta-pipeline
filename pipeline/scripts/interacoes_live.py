"""Interação com o chat numa live (22/11): placar objetivo + momentos candidatos para o pipeline editorial.

  .venv\\Scripts\\python.exe scripts\\interacoes_live.py metricas [eventos.jsonl]   (padrão: o diário mais recente)
  .venv\\Scripts\\python.exe scripts\\interacoes_live.py momentos [eventos.jsonl]   (conversas com o chat que tocaram)

Mede igual em live antiga (sem diretor: reconstrói pelo "enviado"/"resposta") e nova (eventos chat_*), para comparar.
Critérios (DIRETRIZES B5b, ajustáveis): % de mensagens que pediam resposta e tiveram áudio tocado; perdidas sem
registro = 0; espera até a resposta; quantas precisaram de nova tentativa; perguntas que o Bruno teve de repetir.
Os momentos saem com a hora de parede (o pipeline converte para o tempo da gravação) e NÃO viram corte sozinhos:
o editor decide (autonomia editorial), e só entra o que estiver no áudio.
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent
EVENTOS = PASTA / "trabalho" / "coach_lol" / "eventos"


def carregar(arq=None):
    p = Path(arq) if arq else max(EVENTOS.glob("eventos_*.jsonl"), key=lambda x: x.stat().st_mtime)
    return p, [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _t(e):
    return datetime.fromisoformat(e["hora"])


def pedidos_antigos(L):
    """Live sem diretor: cada [CHAT DO YOUTUBE] O espectador ... enviado com turno completo = 1 pedido."""
    out = []
    for i, e in enumerate(L):
        if e.get("tipo") == "enviado" and e.get("completo") in (True, "True") and "] O espectador" in e.get("texto", ""):
            mm = re.search(r'O espectador "([^"]+)" escreveu: "(.*?)"\.', e["texto"])
            quem, t0, res = e.get("para"), _t(e), None
            for x in L[i + 1:]:
                if (_t(x) - t0).total_seconds() > 40:
                    break
                if x.get("tipo") == "resposta" and x.get("de") == quem:
                    res = x
                    break
            out.append({"hora": e["hora"], "quem": quem, "autor": mm.group(1) if mm else "?",
                        "pergunta": mm.group(2) if mm else "", "tocou": bool(res and res.get("tocou") in (True, "True")),
                        "motivo": (res or {}).get("motivo", "sem resposta"), "resposta": (res or {}).get("texto", ""),
                        "espera_s": round((_t(res) - t0).total_seconds(), 1) if res else None})
    return out


def repetidas_pelo_bruno(L, pedidos):
    """Pergunta do chat que não tocou e o Bruno falou parecido no microfone até 90 s depois."""
    import diretor_chat
    n = 0
    for p in pedidos:
        if p["tocou"]:
            continue
        t0 = datetime.fromisoformat(p["hora"])
        if any(e.get("tipo") == "microfone" and 0 < (_t(e) - t0).total_seconds() < 90
               and diretor_chat.parecido(e.get("texto", ""), p["pergunta"], 0.5) for e in L):
            n += 1
    return n


def metricas(arq=None):
    p, L = carregar(arq)
    novo = any(e.get("tipo", "").startswith("chat_") for e in L)
    print(f"Live: {p.name} ({'com diretor' if novo else 'sem diretor (reconstruído)'})")
    if novo:
        c = lambda t: sum(1 for e in L if e.get("tipo") == t)
        resp = [e for e in L if e.get("tipo") == "chat_respondido"]
        esperas = [float(e["espera_s"]) for e in resp if e.get("espera_s") is not None]
        enviados = {e.get("id") for e in L if e.get("tipo") == "chat_enviado"}
        print(f"  recebidas: {c('chat_recebido')} | agrupadas: {c('chat_agrupado')} | enviadas às IAs: {len(enviados)}")
        print(f"  respondidas com áudio: {len({e.get('id') for e in resp})} | novas tentativas: {c('chat_nova_tentativa')}"
              f" | perdidas (com motivo): {c('chat_perdido')} | expiradas (com motivo): {c('chat_expirado')}"
              f" | lidas pelo Bruno: {c('chat_lido_pelo_bruno')}")
        if enviados:
            print(f"  taxa de resposta tocada: {100 * len({e.get('id') for e in resp} & enviados) / len(enviados):.0f}%")
        if esperas:
            esperas.sort()
            print(f"  espera até a resposta: mediana {esperas[len(esperas) // 2]:.0f} s, máx {esperas[-1]:.0f} s")
        for e in L:
            if e.get("tipo") in ("chat_perdido", "chat_expirado"):
                print(f"   - {e['tipo']}: {e.get('autor')}: \"{e.get('texto', '')[:60]}\" ({e.get('motivo')})")
    else:
        ps = pedidos_antigos(L)
        ok = [x for x in ps if x["tocou"]]
        print(f"  pedidos de resposta: {len(ps)} | tocaram: {len(ok)} ({100 * len(ok) / max(1, len(ps)):.0f}%)"
              f" | sem áudio: {len(ps) - len(ok)} (sem registro nem nova tentativa)")
        print(f"  repetidas pelo Bruno no microfone depois: {repetidas_pelo_bruno(L, ps)}")
        mot = {}
        for x in ps:
            if not x["tocou"]:
                mot[x["motivo"]] = mot.get(x["motivo"], 0) + 1
        print(f"  motivos: {mot}")
        es = sorted(x["espera_s"] for x in ok if x["espera_s"] is not None)
        if es:
            print(f"  espera até a resposta: mediana {es[len(es) // 2]:.0f} s, máx {es[-1]:.0f} s")


def momentos(arq=None):
    """Conversas com o chat que tocaram, com a reação do Bruno logo depois (candidatas a Short/trecho de longo)."""
    p, L = carregar(arq)
    novo = any(e.get("tipo") == "chat_respondido" for e in L)
    itens = ([{"hora": e["hora"], "autor": e.get("autor"), "pergunta": e.get("pergunta", ""), "resposta": e.get("resposta", ""),
               "por": e.get("por")} for e in L if e.get("tipo") == "chat_respondido"] if novo else
             [{**x, "por": x["quem"]} for x in pedidos_antigos(L) if x["tocou"]])
    print(f"Momentos com o chat em {p.name} (candidatos; o editor decide e confere no áudio):")
    for it in itens:
        t0 = datetime.fromisoformat(it["hora"])
        reacao = [e.get("texto", "") for e in L if e.get("tipo") == "microfone" and 0 < (_t(e) - t0).total_seconds() < 25]
        risada = any(re.search(r"\b(k{3,}|haha|kkk|rs+)\b", r, re.I) for r in reacao)
        # ★ = a resposta teve corpo E o Bruno reagiu falando sobre ela (não só jogando), ou houve risada
        conversa = any(len(r.split()) >= 6 and not re.search(r"\b(flash|ult|r|drag[aã]o|bar[aã]o|torre)\b", r, re.I)
                       for r in reacao)
        nota = len(it["resposta"]) > 80 and conversa
        print(f"{it['hora'][11:19]} {'★' if (nota or risada) else ' '} {it['autor']}: \"{it['pergunta'][:70]}\" → "
              f"{it['por']}: \"{it['resposta'][:90]}\"" + (f" | Bruno: \"{reacao[0][:60]}\"" if reacao else ""))


if __name__ == "__main__":
    sys.path.insert(0, str(PASTA))
    a = sys.argv[1:]
    if not a or a[0] not in ("metricas", "momentos"):
        print(__doc__)
        sys.exit(1)
    (metricas if a[0] == "metricas" else momentos)(a[1] if len(a) > 1 else None)
