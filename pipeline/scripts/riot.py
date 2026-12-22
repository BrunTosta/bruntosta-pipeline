"""Dados oficiais das partidas pela API da Riot (match-v5): kills com o segundo exato, quem matou quem, dano, inibidores.

Uso:
  .venv\\Scripts\\python.exe scripts\\riot.py --testar                 (confirma a chave e mostra as últimas partidas)
  .venv\\Scripts\\python.exe scripts\\riot.py <projeto>                (encontra a partida da gravação → trabalho\\<projeto>\\riot.json)

Chave: config\\riot_key.txt (uma linha, RGAPI-...). NUNCA mostrar no chat. A chave de desenvolvimento expira a cada 24 h.
Conta: config\\riot_conta.json  {"nome": "BrunTosta", "tag": "EUW"}  (o Riot ID que aparece no cliente: Nome#TAG).
"""
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent
TRABALHO = PASTA / "trabalho"
CHAVE = PASTA / "config" / "riot_key.txt"
CONTA = PASTA / "config" / "riot_conta.json"
REGIAO = "https://europe.api.riotgames.com"  # EUW → cluster europe (account-v1 e match-v5)


def pedir(caminho, **params):
    if not CHAVE.exists():
        raise SystemExit("Falta config\\riot_key.txt (chave da Riot).")
    url = REGIAO + caminho + ("?" + urllib.parse.urlencode(params) if params else "")
    # sem User-Agent próprio a Cloudflare da Riot bloqueia o urllib ("error code: 1010")
    req = urllib.request.Request(url, headers={"X-Riot-Token": CHAVE.read_text(encoding="utf-8").strip(),
                                               "User-Agent": "bruntosta-pipeline/1.0"})
    for tentativa in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429:  # limite de pedidos: esperar
                time.sleep(int(e.headers.get("Retry-After", 5)))
                continue
            if e.code in (401, 403):
                raise SystemExit("A Riot recusou a chave (expirou ou está errada). Gera uma nova em developer.riotgames.com.")
            raise
    raise SystemExit("A Riot continua a limitar os pedidos; tenta daqui a 2 minutos.")


def puuid():
    c = json.loads(CONTA.read_text(encoding="utf-8"))
    nome, tag = urllib.parse.quote(c["nome"]), urllib.parse.quote(c["tag"])
    return pedir(f"/riot/account/v1/accounts/by-riot-id/{nome}/{tag}")["puuid"]


def partidas(pid, n=10, inicio=None, fim=None):
    params = {"count": n}
    if inicio:
        params["startTime"] = int(inicio)
    if fim:
        params["endTime"] = int(fim)
    return pedir(f"/lol/match/v5/matches/by-puuid/{pid}/ids", **params)


def resumo(match_id, pid):
    """Partida + timeline → só o que interessa ao editor. Tempos em segundos de JOGO."""
    m, tl = pedir(f"/lol/match/v5/matches/{match_id}"), pedir(f"/lol/match/v5/matches/{match_id}/timeline")
    info = m["info"]
    nomes = {p["participantId"]: p["championName"] for p in info["participants"]}
    eu = next(p for p in info["participants"] if p["puuid"] == pid)
    minha_equipa = eu["teamId"]
    kills, mortes, assists, estruturas, monstros, compras = [], [], [], [], [], []
    for frame in tl["info"]["frames"]:
        for e in frame["events"]:
            t = round(e["timestamp"] / 1000, 1)
            if e["type"] == "CHAMPION_KILL":
                ev = {"t": t, "assassino": nomes.get(e.get("killerId"), "torre/monstro"),
                      "vitima": nomes.get(e["victimId"]), "assistencias": [nomes[a] for a in e.get("assistingParticipantIds", [])]}
                if e.get("killerId") == eu["participantId"]:
                    kills.append(ev)
                elif e["victimId"] == eu["participantId"]:
                    mortes.append(ev)
                elif eu["participantId"] in e.get("assistingParticipantIds", []):
                    assists.append(ev)
            elif e["type"] == "BUILDING_KILL":
                estruturas.append({"t": t, "tipo": e.get("buildingType"), "rota": e.get("laneType"),
                                   "perdemos": e.get("teamId") == minha_equipa})
            elif e["type"] == "ELITE_MONSTER_KILL":
                monstros.append({"t": t, "monstro": e.get("monsterSubType") or e.get("monsterType"),
                                 "nossa": e.get("killerTeamId") == minha_equipa})
            elif e["type"] == "CHAMPION_SPECIAL_KILL" and e.get("killerId") == eu["participantId"]:
                kills.append({"t": t, "especial": e.get("killType"), "multikill": e.get("multiKillLength")})
            elif e["type"] in ("ITEM_PURCHASED", "ITEM_UNDO", "ITEM_SOLD") and e.get("participantId") == eu["participantId"]:
                compras.append({"t": t, "tipo": e["type"], "item": e.get("itemId") or e.get("beforeId")})
    return {
        "match_id": match_id, "inicio": datetime.fromtimestamp(info["gameStartTimestamp"] / 1000).isoformat(),
        "duracao_s": info["gameDuration"], "fila": info["queueId"],
        "campeao": eu["championName"], "rota": eu["teamPosition"], "vitoria": eu["win"],
        "kda": f"{eu['kills']}/{eu['deaths']}/{eu['assists']}", "dano_campeoes": eu["totalDamageDealtToChampions"],
        "ouro": eu["goldEarned"], "farm": eu["totalMinionsKilled"] + eu["neutralMinionsKilled"],
        "multikills": {"double": eu["doubleKills"], "triple": eu["tripleKills"], "quadra": eu["quadraKills"], "penta": eu["pentaKills"]},
        "first_blood": eu["firstBloodKill"],
        "maior_dano_da_partida": eu["totalDamageDealtToChampions"] == max(p["totalDamageDealtToChampions"] for p in info["participants"]),
        "adversario_rota": next((f"{p['championName']} {p['kills']}/{p['deaths']}/{p['assists']}" for p in info["participants"]
                                 if p["teamId"] != minha_equipa and p["teamPosition"] == eu["teamPosition"]), None),
        "kills": kills, "mortes": mortes, "assists": assists, "estruturas": estruturas, "monstros": monstros,
        # build para mostrar no vídeo (ícones no Data Dragon): itens finais, runas e feitiços
        "itens_finais": [eu[f"item{i}"] for i in range(7) if eu[f"item{i}"]],
        "runas": {"primaria": eu["perks"]["styles"][0]["style"], "secundaria": eu["perks"]["styles"][1]["style"],
                  "escolhas": [s["perk"] for st in eu["perks"]["styles"] for s in st["selections"]],
                  "fragmentos": list(eu["perks"]["statPerks"].values())},
        "feiticos": [eu["summoner1Id"], eu["summoner2Id"]], "compras": compras,
    }


def inicio_gravacao(projeto):
    """'2026-10-31_12-31-31...' → datetime local do início da gravação (nome do ficheiro do OBS)."""
    m = re.match(r"(\d{4}-\d{2}-\d{2})_(\d{2})-(\d{2})-(\d{2})", projeto)
    return datetime.strptime(f"{m.group(1)} {m.group(2)}:{m.group(3)}:{m.group(4)}", "%Y-%m-%d %H:%M:%S")


def todas_do_projeto(projeto, duracao_s):
    """Gravação com várias partidas (12/11): uma riot_j<n>.json por partida que começou durante a gravação.
    Também escreve riot.json (a 1.ª), para os scripts de uma partida só."""
    pid = puuid()
    gravacao = inicio_gravacao(projeto).timestamp()
    ids = partidas(pid, 10, inicio=gravacao - 600, fim=gravacao + duracao_s)
    jogos = []
    for i in ids:
        r = resumo(i, pid)
        r["inicio_jogo_na_gravacao_s"] = round(datetime.fromisoformat(r["inicio"]).timestamp() - gravacao, 1)
        if -120 <= r["inicio_jogo_na_gravacao_s"] <= duracao_s - 300:
            jogos.append(r)
    jogos.sort(key=lambda r: r["inicio_jogo_na_gravacao_s"])
    if not jogos:
        raise SystemExit("Nenhuma partida encontrada para a hora desta gravação.")
    pasta = TRABALHO / projeto
    for n, r in enumerate(jogos, 1):
        (pasta / f"riot_j{n}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  partida {n}: {r['campeao']} {r['rota']} · {'vitória' if r['vitoria'] else 'derrota'} · {r['kda']} · "
              f"{r['dano_campeoes']:,} de dano · vs {r['adversario_rota']}")
    (pasta / "riot.json").write_text(json.dumps(jogos[0], ensure_ascii=False, indent=1), encoding="utf-8")
    return jogos


def para_projeto(projeto):
    pid = puuid()
    gravacao = inicio_gravacao(projeto).timestamp()
    ids = partidas(pid, 5, inicio=gravacao - 600, fim=gravacao + 4 * 3600)
    if not ids:
        raise SystemExit("Nenhuma partida encontrada para a hora desta gravação.")
    candidatos = [resumo(i, pid) for i in ids]
    r = min(candidatos, key=lambda c: abs(datetime.fromisoformat(c["inicio"]).timestamp() - gravacao))
    r["inicio_jogo_na_gravacao_s"] = round(datetime.fromisoformat(r["inicio"]).timestamp() - gravacao, 1)
    (TRABALHO / projeto / "riot.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{r['campeao']} {r['rota']} · {'vitória' if r['vitoria'] else 'derrota'} · {r['kda']} · "
          f"{r['dano_campeoes']:,} de dano · {len(r['kills'])} eventos de kill · vs {r['adversario_rota']}")
    return r


if __name__ == "__main__":
    if "--testar" in sys.argv:
        pid = puuid()
        for i in partidas(pid, 5):
            r = resumo(i, pid)
            print(f"{r['inicio'][:16]}  {r['campeao']:<12} {r['rota']:<8} {'V' if r['vitoria'] else 'D'}  {r['kda']:<9} "
                  f"{r['dano_campeoes']:>7,} dano")
    else:
        for p in sys.argv[1:]:
            para_projeto(p)
