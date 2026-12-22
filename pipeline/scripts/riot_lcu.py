r"""Dados oficiais da partida pelo CLIENTE do LoL (API local, lockfile), sem a chave da Riot (30/11).

Por que existe: depois da formatação de 29/11 não havia config\riot_key.txt (a chave de desenvolvimento vence em
24 h). O cliente aberto guarda o histórico oficial da conta: estatísticas finais + timeline com kills, assistências,
objetivos, torres e o ouro de cada jogador por minuto. Este script converte isso para o formato match-v5 e reaproveita
SEM ALTERAR o riot.resumo() e o riot_extra.calcular(). Saída idêntica à do processar.py:
  trabalho\<projeto>\riot_j1.json, riot.json, riot_extra_j1.json  (+ lcu_jogo.json / lcu_timeline.json crus)

Limites do cliente (registrados em "fonte_limites" no JSON):
  - a timeline do cliente NÃO traz compras de itens (compras = []); itens finais e runas vêm das estatísticas finais;
  - não traz a rota oficial (teamPosition): é estimada pela posição no mapa entre 3 e 10 min ("rota_estimada": true);
  - não traz os fragmentos de runa (statPerks) nem o gameStartTimestamp; o início do jogo na gravação é estimado
    (gameCreation + carregamento) e deve ser corrigido pelo HUD (editar.desvio_riot / kda.json) quando houver.

Uso: .venv\Scripts\python.exe scripts\riot_lcu.py <projeto> [--jogo <gameId>]
Só leitura no cliente. Nunca imprime nem grava a senha do lockfile.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

import requests
import urllib3

sys.path.insert(0, str(Path(__file__).resolve().parent))
import riot  # noqa: E402  (resumo/inicio_gravacao; pedir() é trocado só dentro deste processo)
import riot_extra  # noqa: E402

urllib3.disable_warnings()
PASTA = Path(__file__).resolve().parent.parent
TRABALHO = PASTA / "trabalho"
LOCKFILES = [Path(r"C:\Riot Games\League of Legends\lockfile"), Path(r"D:\Riot Games\League of Legends\lockfile")]
CARREGAMENTO_S = 75  # gameCreation → relógio 0:00 do jogo (seleção já acabou); o HUD corrige depois


def sessao():
    lf = next((p for p in LOCKFILES if p.exists()), None)
    if not lf:
        raise SystemExit("Cliente do LoL fechado: abra o cliente para ler o histórico.")
    partes = lf.read_text(encoding="utf-8").split(":")
    s = requests.Session()
    s.auth = ("riot", partes[3])
    s.verify = False
    return s, f"https://127.0.0.1:{partes[2]}"


def campeoes():
    dd = sorted((PASTA / "recursos" / "ddragon").glob("*/champion.json"))
    d = json.loads(dd[-1].read_text(encoding="utf-8"))["data"]
    return {int(v["key"]): v["id"] for v in d.values()}


def rota_por_posicao(frames, pid):
    """Rota mais frequente entre 3 e 10 min, pela posição (mapa 0–15000)."""
    from collections import Counter
    c = Counter()
    for f in frames:
        if not (180000 <= f["timestamp"] <= 600000):
            continue
        pf = f["participantFrames"].get(str(pid), {})
        x, y = (pf.get("position") or {}).get("x", 0), (pf.get("position") or {}).get("y", 0)
        if x < 4000 and y > 9500 or y > 11500 and x < 9000:
            c["TOP"] += 1
        elif x > 10500 and y < 5500 or x > 6000 and y < 3500:
            c["BOTTOM"] += 1
        elif abs(x - y) < 2500:
            c["MIDDLE"] += 1
        else:
            c["JUNGLE"] += 1
    return c.most_common(1)[0][0] if c else ""


def para_v5(jogo, tl, nomes):
    ident = {i["participantId"]: i["player"] for i in jogo["participantIdentities"]}
    parts = []
    for p in jogo["participants"]:
        st, pid = p["stats"], p["participantId"]
        parts.append({
            "participantId": pid, "puuid": ident[pid].get("puuid"), "teamId": p["teamId"],
            "championName": nomes.get(p["championId"], str(p["championId"])),
            "teamPosition": rota_por_posicao(tl["frames"], pid), "win": bool(st["win"]),
            "kills": st["kills"], "deaths": st["deaths"], "assists": st["assists"],
            "totalDamageDealtToChampions": st["totalDamageDealtToChampions"], "goldEarned": st["goldEarned"],
            "totalMinionsKilled": st["totalMinionsKilled"], "neutralMinionsKilled": st["neutralMinionsKilled"],
            "doubleKills": st["doubleKills"], "tripleKills": st["tripleKills"], "quadraKills": st["quadraKills"],
            "pentaKills": st["pentaKills"], "firstBloodKill": st["firstBloodKill"],
            **{f"item{i}": st[f"item{i}"] for i in range(7)},
            "perks": {"styles": [{"style": st["perkPrimaryStyle"], "selections": [{"perk": st[f"perk{i}"]} for i in range(4)]},
                                 {"style": st["perkSubStyle"], "selections": [{"perk": st[f"perk{i}"]} for i in (4, 5)]}],
                      "statPerks": {}},
            "summoner1Id": p["spell1Id"], "summoner2Id": p["spell2Id"],
        })
    # ELITE_MONSTER_KILL do cliente vem com killerId; o time vem do participante
    time_de = {p["participantId"]: p["teamId"] for p in jogo["participants"]}
    frames = []
    for f in tl["frames"]:
        evs = []
        for e in f.get("events", []):
            e = dict(e)
            if e["type"] == "ELITE_MONSTER_KILL" and not e.get("killerTeamId"):
                e["killerTeamId"] = time_de.get(e.get("killerId"))
            evs.append(e)
        frames.append({**f, "events": evs})
    inicio = jogo["gameCreation"] + CARREGAMENTO_S * 1000
    mid = f"{jogo['platformId']}_{jogo['gameId']}"
    m = {"metadata": {"matchId": mid}, "info": {"participants": parts, "gameStartTimestamp": inicio,
                                                  "gameDuration": jogo["gameDuration"], "queueId": jogo["queueId"]}}
    return m, {"info": {"frames": frames}}


def para_projeto(projeto, jogo_id=None):
    pasta = TRABALHO / projeto
    pasta.mkdir(parents=True, exist_ok=True)
    s, base = sessao()
    eu = s.get(base + "/lol-summoner/v1/current-summoner", timeout=10).json()
    if not jogo_id:
        gravacao = riot.inicio_gravacao(projeto).timestamp() * 1000
        hist = s.get(base + f"/lol-match-history/v1/products/lol/{eu['puuid']}/matches?begIndex=0&endIndex=10", timeout=15).json()
        jogos = hist["games"]["games"]
        jogo_id = min(jogos, key=lambda g: abs(g["gameCreation"] - gravacao))["gameId"]
    jogo = s.get(base + f"/lol-match-history/v1/games/{jogo_id}", timeout=15).json()
    tl = s.get(base + f"/lol-match-history/v1/game-timelines/{jogo_id}", timeout=15).json()
    (pasta / "lcu_jogo.json").write_text(json.dumps(jogo, ensure_ascii=False), encoding="utf-8")
    (pasta / "lcu_timeline.json").write_text(json.dumps(tl, ensure_ascii=False), encoding="utf-8")
    m, t5 = para_v5(jogo, tl, campeoes())
    original = riot.pedir
    riot.pedir = lambda caminho, **k: t5 if caminho.endswith("/timeline") else m
    try:
        r = riot.resumo(m["metadata"]["matchId"], eu["puuid"])
    finally:
        riot.pedir = original
    r["inicio_jogo_na_gravacao_s"] = round(datetime.fromisoformat(r["inicio"]).timestamp() - riot.inicio_gravacao(projeto).timestamp(), 1)
    r["fonte"] = "cliente do LoL (API local, lockfile)"
    r["rota_estimada"] = True
    r["encerrou_por_rendicao"] = bool(jogo["participants"][0]["stats"].get("gameEndedInSurrender"))
    r["fonte_limites"] = ["sem compras de itens na timeline", "rota estimada pela posição", "sem fragmentos de runa",
                          f"início estimado: gameCreation + {CARREGAMENTO_S} s (corrigir pelo HUD)"]
    for nome in ("riot_j1.json", "riot.json"):
        (pasta / nome).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    ex = riot_extra.calcular(m, t5, eu["puuid"])
    (pasta / "riot_extra_j1.json").write_text(json.dumps(ex, ensure_ascii=False, indent=1), encoding="utf-8")
    pk = ex["placar_kills"][-1] if ex["placar_kills"] else {"meu_time": 0, "inimigo": 0}
    print(f"{r['campeao']} {r['rota']}(estimada) · {'vitória' if r['vitoria'] else 'derrota'} · {r['kda']} · "
          f"{r['dano_campeoes']:,} de dano · {r['duracao_s'] // 60}:{r['duracao_s'] % 60:02d} · placar {pk['meu_time']} x {pk['inimigo']} · "
          f"multikills {r['multikills']} · início na gravação ~{r['inicio_jogo_na_gravacao_s']} s")
    return r


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    para_projeto(sys.argv[1], sys.argv[sys.argv.index("--jogo") + 1] if "--jogo" in sys.argv else None)
