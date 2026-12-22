"""Cartões aprovados (Bruno 26/11: só RUNAS no começo e FIM DE PARTIDA no fim) para a partida de 30/11 01:49.
Reaproveita cartoes_novos.py / gerar.py SEM ALTERAR: troca só a leitura dos dados (riot_lcu: cliente do LoL, dados oficiais)
e a pasta de saída. Ajustes de texto: sem "PARTIDA 1" (gravação de uma partida só); sem fragmentos (o cliente não informa).
Uso: .venv\\Scripts\\python.exe -X utf8 trabalho\\producao_2026-11-30\\cartoes.py   → runas/ e fim/ (index.html + sons.json)"""
import json
import shutil
import sys
from pathlib import Path

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
C = RAIZ / "trabalho" / "amostras_2026-11-24" / "cartoes_animados"
PROJ = RAIZ / "trabalho" / "2026-11-30_01-49-46"
sys.path.insert(0, str(C))
sys.path.insert(0, str(RAIZ / "scripts"))
import cartoes_novos as cn  # noqa: E402
import riot  # noqa: E402
import riot_lcu  # noqa: E402

r = json.loads((PROJ / "riot_j1.json").read_text(encoding="utf-8"))
jogo = json.loads((PROJ / "lcu_jogo.json").read_text(encoding="utf-8"))
tl = json.loads((PROJ / "lcu_timeline.json").read_text(encoding="utf-8"))
m5, _ = riot_lcu.para_v5(jogo, tl, riot_lcu.campeoes())
eu = next(i["player"]["puuid"] for i in jogo["participantIdentities"]
          if i["player"].get("gameName") == "BrunTosta")

cn.AQUI = AQUI
cn.ler = lambda j: (r, m5["info"])
riot.puuid = lambda: eu

# ícones que os cartões copiam do cache local (baixa do Data Dragon público se faltar)
v = cn.versao().name
img = cn.DD / "img"
img.mkdir(parents=True, exist_ok=True)
for iid in r["itens_finais"]:
    cn.baixa(f"https://ddragon.leagueoflegends.com/cdn/{v}/img/item/{iid}.png", img / f"item_{iid}.png")
cn.baixa(f"https://ddragon.leagueoflegends.com/cdn/{v}/img/champion/{r['campeao']}.png", img / f"campeao_{r['campeao']}.png")

for pasta in (cn.runas(1), cn.fim(1)):
    destino = AQUI / ("runas" if "runas" in pasta.name else "fim")
    if destino.exists():
        shutil.rmtree(destino)
    pasta.rename(destino)
    h = destino / "index.html"
    t = h.read_text(encoding="utf-8").replace(" · PARTIDA 1", "").replace("FRAGMENTOS · FEITIÇOS", "FEITIÇOS")
    h.write_text(t, encoding="utf-8")
    print(destino)
