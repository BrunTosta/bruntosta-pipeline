"""Dados extras da timeline da Riot para a "prova gráfica" (F1, 14/11): vantagem de ouro por minuto e placar de kills.
SOMA ao riot.py (não o altera): só LÊ da API (match-v5) e escreve arquivos NOVOS em trabalho\\<projeto>\\riot_extra_j<n>.json.
Por que: o riot.py já baixa a timeline, mas só guarda os eventos do Bruno; o gráfico de virada e o placar adverso
(ex.: 27 x 38) precisam do time inteiro. Tudo vem da Riot: nada é estimado nem inventado.

Uso: .venv\\Scripts\\python.exe scripts\\riot_extra.py <projeto>     (usa riot_j<n>.json ou riot.json para achar a partida)
     .venv\\Scripts\\python.exe scripts\\riot_extra.py --teste        (testa o cálculo com dados sintéticos, sem API)
Saída (por partida): {"match_id", "ouro_por_min": [{"min", "meu_time", "inimigo", "diff"}],
  "placar_kills": [{"t", "meu_time", "inimigo"}], "pior_momento": {...}, "melhor_momento": {...}, "final": {...}}
Chave da Riot: config\\riot_key.txt, lida pelo riot.py. NUNCA mostrar no chat.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

PASTA = Path(__file__).resolve().parent.parent
TRABALHO = PASTA / "trabalho"


def calcular(match, timeline, pid):
    """match/timeline = respostas da Riot; pid = puuid do Bruno. Função pura (testável sem API)."""
    info = match["info"]
    eu = next(p for p in info["participants"] if p["puuid"] == pid)
    equipa = {p["participantId"]: p["teamId"] for p in info["participants"]}
    meu_time = eu["teamId"]
    ouro, placar = [], []
    k_meu = k_inim = 0
    for frame in timeline["info"]["frames"]:
        soma = {}
        for pf_id, pf in frame.get("participantFrames", {}).items():
            tid = equipa.get(int(pf_id))
            if tid is not None:
                soma[tid] = soma.get(tid, 0) + pf.get("totalGold", 0)
        if len(soma) == 2:
            m = soma.get(meu_time, 0)
            i = sum(v for t, v in soma.items() if t != meu_time)
            ouro.append({"min": round(frame["timestamp"] / 60000, 1), "meu_time": m, "inimigo": i, "diff": m - i})
        for e in frame.get("events", []):
            if e.get("type") != "CHAMPION_KILL":
                continue
            quem = equipa.get(e.get("killerId"))
            if quem is None:  # execução por torre/monstro: não conta como kill de campeão de nenhum lado
                continue
            if quem == meu_time:
                k_meu += 1
            else:
                k_inim += 1
            placar.append({"t": round(e["timestamp"] / 1000, 1), "meu_time": k_meu, "inimigo": k_inim})
    res = {"match_id": match["metadata"]["matchId"], "meu_time_id": meu_time, "ouro_por_min": ouro, "placar_kills": placar}
    if ouro:
        pior = min(ouro, key=lambda o: o["diff"])
        melhor = max(ouro, key=lambda o: o["diff"])
        res["pior_momento"], res["melhor_momento"], res["final"] = pior, melhor, ouro[-1]
    return res


def para_projeto(projeto):
    import riot  # reaproveita pedir()/puuid(); só leitura
    pasta = TRABALHO / projeto
    fontes = sorted(pasta.glob("riot_j*.json")) or [pasta / "riot.json"]
    pid = riot.puuid()
    saidas = []
    for n, f in enumerate(fontes, 1):
        match_id = json.loads(f.read_text(encoding="utf-8"))["match_id"]
        m = riot.pedir(f"/lol/match/v5/matches/{match_id}")
        tl = riot.pedir(f"/lol/match/v5/matches/{match_id}/timeline")
        r = calcular(m, tl, pid)
        destino = pasta / f"riot_extra_j{n}.json"
        destino.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        pm = r.get("pior_momento", {})
        print(f"  partida {n} ({match_id}): pior momento {pm.get('diff'):+,} de ouro aos {pm.get('min')} min - "
              f"placar final de kills {r['placar_kills'][-1]['meu_time']} x {r['placar_kills'][-1]['inimigo']} -> {destino.name}")
        saidas.append(destino)
    return saidas


def teste():
    """Dados sintéticos: 2 times de 2 jogadores; confere ouro, diff, kills e que execução de torre não conta."""
    match = {"metadata": {"matchId": "TESTE_1"}, "info": {"participants": [
        {"puuid": "eu", "participantId": 1, "teamId": 100}, {"puuid": "a", "participantId": 2, "teamId": 100},
        {"puuid": "b", "participantId": 3, "teamId": 200}, {"puuid": "c", "participantId": 4, "teamId": 200}]}}

    def pf(g1, g2, g3, g4):
        return {"1": {"totalGold": g1}, "2": {"totalGold": g2}, "3": {"totalGold": g3}, "4": {"totalGold": g4}}
    tl = {"info": {"frames": [
        {"timestamp": 0, "participantFrames": pf(500, 500, 500, 500), "events": []},
        {"timestamp": 60000, "participantFrames": pf(700, 600, 900, 800),
         "events": [{"type": "CHAMPION_KILL", "timestamp": 50000, "killerId": 3, "victimId": 1},
                    {"type": "CHAMPION_KILL", "timestamp": 55000, "killerId": 0, "victimId": 2}]},
        {"timestamp": 120000, "participantFrames": pf(1500, 1400, 1000, 900),
         "events": [{"type": "CHAMPION_KILL", "timestamp": 100000, "killerId": 1, "victimId": 3},
                    {"type": "CHAMPION_KILL", "timestamp": 110000, "killerId": 2, "victimId": 4}]}]}}
    r = calcular(match, tl, "eu")
    assert [o["diff"] for o in r["ouro_por_min"]] == [0, 1300 - 1700, 2900 - 1900], r["ouro_por_min"]
    assert r["pior_momento"]["min"] == 1.0 and r["pior_momento"]["diff"] == -400
    assert r["melhor_momento"]["diff"] == 1000
    assert [(p["meu_time"], p["inimigo"]) for p in r["placar_kills"]] == [(0, 1), (1, 1), (2, 1)], r["placar_kills"]
    final = r["placar_kills"][-1]
    assert (final["meu_time"], final["inimigo"]) == (2, 1), final  # execução (killerId 0) ignorada
    print("teste ok:", json.dumps({"diff": [o["diff"] for o in r["ouro_por_min"]], "placar_final": final}))


if __name__ == "__main__":
    if "--teste" in sys.argv:
        teste()
    elif len(sys.argv) > 1:
        for p in sys.argv[1:]:
            para_projeto(p)
    else:
        print(__doc__)
