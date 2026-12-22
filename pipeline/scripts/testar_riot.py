"""Testa a chave da API oficial da Riot (30/11) sem imprimi-la.
1) status da plataforma EUW1; 2) a conta do config/riot_conta.json (account-v1, cluster europe);
3) a última partida dessa conta (match-v5). Mostra só códigos HTTP e o ID da partida."""
import json
import sys
from pathlib import Path

import requests

PASTA = Path(__file__).resolve().parent.parent
k = (PASTA / "config" / "riot_key.txt").read_text(encoding="utf-8").strip()
conta = json.loads((PASTA / "config" / "riot_conta.json").read_text(encoding="utf-8"))
H = {"X-Riot-Token": k}


def get(url):
    return requests.get(url, headers=H, timeout=30)


ok = True
r = get("https://euw1.api.riotgames.com/lol/status/v4/platform-data")
print("1. Status EUW1:", "OK" if r.status_code == 200 else f"HTTP {r.status_code}")
ok &= r.status_code == 200
r = get(f"https://europe.api.riotgames.com/riot/account/v1/accounts/by-riot-id/{conta['nome']}/{conta['tag']}")
print("2. Conta (account-v1):", "OK" if r.status_code == 200 else f"HTTP {r.status_code}")
ok &= r.status_code == 200
if r.status_code == 200:
    puuid = r.json()["puuid"]
    m = get(f"https://europe.api.riotgames.com/lol/match/v5/matches/by-puuid/{puuid}/ids?count=1")
    print("3. Última partida (match-v5):", m.json()[0] if m.status_code == 200 and m.json() else f"HTTP {m.status_code}")
    ok &= m.status_code == 200
if not ok:
    print("401/403 = chave inválida ou vencida (a de desenvolvimento vence em 24 h); 429 = limite de pedidos.")
sys.exit(0 if ok else 1)
