"""Leitura somente local da seleção de campeões do cliente do LoL.

Nunca registra nem devolve a senha do lockfile. Expõe apenas fase, campeão, posição,
aliados/inimigos visíveis e bans para o Rito conversar antes da partida.
"""
import json
import os
from pathlib import Path

import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

AQUI = Path(__file__).resolve().parent
LOCKFILES = [
    Path(os.environ.get("LEAGUE_LOCKFILE", "")),
    Path(r"C:\Riot Games\League of Legends\lockfile"),
    Path(r"D:\Riot Games\League of Legends\lockfile"),
]
ROTAS = {"top": "top", "jungle": "jungle", "middle": "mid", "bottom": "bot", "utility": "suporte", "": "?"}


def _mapa_campeoes():
    raiz = AQUI / "recursos" / "ddragon"
    versoes = [p for p in raiz.glob("*") if p.is_dir() and (p / "champion.json").exists()]
    if not versoes:
        return {}
    def chave(p):
        try:
            return tuple(int(x) for x in p.name.split("."))
        except Exception:
            return (0,)
    try:
        dados = json.loads((max(versoes, key=chave) / "champion.json").read_text(encoding="utf-8"))["data"]
        return {int(c["key"]): c["name"] for c in dados.values()}
    except Exception:
        return {}


class Selecao:
    def __init__(self):
        self.nomes = _mapa_campeoes()

    def _acesso(self):
        lock = next((p for p in LOCKFILES if str(p) and p.is_file()), None)
        if not lock:
            return None
        try:
            _nome, _pid, porta, senha, protocolo = lock.read_text(encoding="utf-8").strip().split(":", 4)
            sessao = requests.Session()
            sessao.auth = ("riot", senha)
            sessao.verify = False
            return sessao, f"{protocolo}://127.0.0.1:{porta}"
        except Exception:
            return None

    def _get(self, rota):
        acesso = self._acesso()
        if not acesso:
            return None
        sessao, base = acesso
        try:
            r = sessao.get(base + rota, timeout=1.2)
            return r.json() if r.status_code == 200 else None
        except Exception:
            return None

    def fase(self):
        return self._get("/lol-gameflow/v1/gameflow-phase") or ""

    def interpretar(self, dados):
        if not dados:
            return None
        celula = dados.get("localPlayerCellId")
        meu = next((p for p in dados.get("myTeam", []) if p.get("cellId") == celula), {})
        acoes = [a for rodada in dados.get("actions", []) for a in rodada if a.get("actorCellId") == celula]
        pick = next((a for a in reversed(acoes) if a.get("type") == "pick" and a.get("championId")), None)
        campeao_id = int(meu.get("championId") or (pick or {}).get("championId") or meu.get("championPickIntent") or 0)
        travado = bool(meu.get("championId") or ((pick or {}).get("completed")))
        posicao = ROTAS.get(meu.get("assignedPosition", ""), meu.get("assignedPosition") or "?")

        def lista_time(chave):
            return [self.nomes.get(int(p.get("championId") or p.get("championPickIntent") or 0), "")
                    for p in dados.get(chave, []) if int(p.get("championId") or p.get("championPickIntent") or 0)]

        aliados = lista_time("myTeam")
        inimigos = lista_time("theirTeam")
        bans = dados.get("bans") or {}
        banidos = [self.nomes.get(int(i), "") for i in (bans.get("myTeamBans", []) + bans.get("theirTeamBans", [])) if i]
        campeao = self.nomes.get(campeao_id, f"campeão {campeao_id}" if campeao_id else "")
        estado = {
            "campeao": campeao,
            "campeao_id": campeao_id,
            "travado": travado,
            "posicao": posicao,
            "aliados": [x for x in aliados if x],
            "inimigos": [x for x in inimigos if x],
            "banidos": [x for x in banidos if x],
        }
        # Só a escolha do próprio jogador dispara nova fala; picks inimigos continuam no resumo,
        # mas não fazem o Rito interromper cinco vezes enquanto a seleção se completa.
        estado["chave"] = (campeao_id, travado, posicao)
        return estado

    def estado(self):
        if self.fase() != "ChampSelect":
            return None
        return self.interpretar(self._get("/lol-champ-select/v1/session"))

    def resumo(self, estado=None):
        e = estado or self.estado()
        if not e:
            return "Fora da seleção de campeões."
        escolha = (("campeão travado: " if e["travado"] else "campeão considerado: ") + e["campeao"]
                   if e["campeao"] else "campeão ainda não escolhido")
        partes = [f"Seleção de campeões; posição: {e['posicao']}; {escolha}."]
        if e["aliados"]:
            partes.append("Aliados visíveis: " + ", ".join(e["aliados"]) + ".")
        if e["inimigos"]:
            partes.append("Inimigos visíveis: " + ", ".join(e["inimigos"]) + ".")
        if e["banidos"]:
            partes.append("Banidos: " + ", ".join(e["banidos"]) + ".")
        return " ".join(partes)
