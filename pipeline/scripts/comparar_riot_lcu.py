"""Compara a partida pela API oficial da Riot com o que o cliente do LoL (riot_lcu.py) gravou no projeto (30/11).
Uso: .venv\\Scripts\\python.exe scripts\\comparar_riot_lcu.py <projeto> <matchId>
Mostra só os números do jogador do canal (KDA, dano, farm, ouro, resultado, duração, multikills) lado a lado."""
import json
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PASTA / "scripts"))
import riot  # noqa: E402

proj, mid = sys.argv[1], sys.argv[2]
lcu = json.loads((PASTA / "trabalho" / proj / "lcu_jogo.json").read_text(encoding="utf-8"))
conta = json.loads((PASTA / "config" / "riot_conta.json").read_text(encoding="utf-8"))
of = riot.pedir(f"/lol/match/v5/matches/{mid}")
puuid = riot.pedir(f"/riot/account/v1/accounts/by-riot-id/{conta['nome']}/{conta['tag']}")["puuid"]
p = next(x for x in of["info"]["participants"] if x["puuid"] == puuid)

# cliente: o participante do canal é o que tem o mesmo campeão e o mesmo time no lcu_jogo
lp = next(x for x in lcu["participants"] if x["championId"] == p["championId"] and x["teamId"] == p["teamId"])
s = lp["stats"]
linhas = [
    ("campeão (id)", p["championId"], lp["championId"]),
    ("vitória", p["win"], s.get("win")),
    ("kills", p["kills"], s.get("kills")),
    ("mortes", p["deaths"], s.get("deaths")),
    ("assistências", p["assists"], s.get("assists")),
    ("dano a campeões", p["totalDamageDealtToChampions"], s.get("totalDamageDealtToChampions")),
    ("farm (tropas + selva)", p["totalMinionsKilled"] + p["neutralMinionsKilled"],
     s.get("totalMinionsKilled", 0) + s.get("neutralMinionsKilled", 0)),
    ("ouro", p["goldEarned"], s.get("goldEarned")),
    ("double kills", p["doubleKills"], s.get("doubleKills")),
    ("triple kills", p["tripleKills"], s.get("tripleKills")),
    ("duração (s)", of["info"]["gameDuration"], lcu.get("gameDuration")),
    ("rota oficial (teamPosition)", p.get("teamPosition"), "(cliente não traz)"),
]
dif = 0
print(f"{'campo':<28}{'API oficial':>16}{'cliente LoL':>20}")
for nome, a, b in linhas:
    marca = "" if (b == a or isinstance(b, str)) else "  <- DIFERENTE"
    dif += bool(marca)
    print(f"{nome:<28}{str(a):>16}{str(b):>20}{marca}")
print("Tudo igual." if not dif else f"{dif} campo(s) diferente(s).")
