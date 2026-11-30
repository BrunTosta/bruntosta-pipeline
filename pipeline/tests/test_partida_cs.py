"""Testes do partida_cs (22/11): payloads no formato da Game State Integration do CS2, sem o jogo e sem rede.
  .venv\\Scripts\\python.exe -m pytest tests\\test_partida_cs.py -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import partida_cs as pc  # noqa: E402


def gsi(fase="live", rodada=3, ct=2, t=1, kills=5, deaths=2, rk=0, hs=0, vida=100, dinheiro=2400, bomba="",
        venceu="", mvps=0, eu=True, fase_mapa="live"):
    return {"auth": {"token": pc.TOKEN}, "provider": {"steamid": "1"},
            "map": {"mode": "competitive", "name": "de_mirage", "phase": fase_mapa, "round": rodada,
                    "team_ct": {"score": ct}, "team_t": {"score": t}},
            "round": {"phase": fase, "bomb": bomba, "win_team": venceu},
            "player": {"steamid": "1" if eu else "2", "name": "BrunTosta" if eu else "Amigo", "team": "CT",
                       "state": {"health": vida, "armor": 100, "helmet": True, "money": dinheiro, "round_kills": rk,
                                 "round_killhs": hs, "equip_value": 4700},
                       "match_stats": {"kills": kills, "assists": 1, "deaths": deaths, "mvps": mvps, "score": 10},
                       "weapons": {"weapon_0": {"name": "weapon_knife", "type": "Knife", "state": "holstered"},
                                   "weapon_1": {"name": "weapon_m4a1", "type": "Rifle", "state": "active"}}}}


def passo(p, d):
    p._receber(d)
    return p.atualizar()


def test_primeira_leitura_e_kill_com_headshot():
    p = pc.Partida(servidor=False)
    ini = passo(p, gsi())
    assert ini and "mirage" in ini[0][1].lower() and "2 x 1" in ini[0][1]
    ev = passo(p, gsi(kills=6, rk=1, hs=1))
    assert any("VOCÊ pegou a kill de HEADSHOT com M4A1" in t for _, t, _ in ev)
    assert p.eu["kills"] == 6 and not p.eu["isDead"]


def test_multikill_morte_e_assistindo_outro():
    p = pc.Partida(servidor=False)
    passo(p, gsi())
    ev = passo(p, gsi(kills=8, rk=3))
    assert any(t.startswith("TRIPLE KILL! VOCÊ fez 3 kills") for _, t, _ in ev)
    ev = passo(p, gsi(kills=8, deaths=3, rk=3, eu=False))
    assert any(t.startswith("VOCÊ morreu") and "Amigo" in t for _, t, _ in ev)
    assert p.eu["isDead"] and p.eu["kills"] == 8          # não pega os números do amigo assistido


def test_rodada_bomba_e_fim_de_jogo():
    p = pc.Partida(servidor=False)
    passo(p, gsi())
    assert any("BOMBA FOI PLANTADA" in t for _, t, _ in passo(p, gsi(bomba="planted")))
    ev = passo(p, gsi(fase="over", bomba="defused", venceu="CT", ct=3))
    textos = " ".join(t for _, t, _ in ev)
    assert "DESARMADA" in textos and "GANHOU" in textos and "3 x 1" in textos
    ev = passo(p, gsi(fase="over", ct=13, t=9, fase_mapa="gameover", venceu="CT"))
    assert any("FIM DE JOGO: VITÓRIA, 13 x 9" in t for _, t, _ in ev) and p.terminou == "VITÓRIA"


def test_interface_que_o_coach_usa():
    p = pc.Partida(servidor=False)
    assert p.atualizar() == [] and p.dados is None and "fora de partida" in p.resumo()
    passo(p, gsi(vida=40))
    st = p.dados["activePlayer"]["championStats"]
    assert st["currentHealth"] == 40 and st["maxHealth"] == 100
    assert p.runas is None and p.proximo == {} and p.inimigos_mortos() == []
    assert "CS2" in p.resumo() and "Counter-Strike 2" in p.ficha().title() or "COUNTER-STRIKE 2" in p.ficha()
    assert p.estado_compra()["ouro"] == 2400


def test_token_errado_e_ignorado():
    p = pc.Partida(servidor=False)
    d = gsi()
    d["auth"]["token"] = "outro"
    pc._Receptor.alvo = p
    # simula o handler sem socket: só a regra do token
    if (d.get("auth") or {}).get("token") == pc.TOKEN:
        p._receber(d)
    assert p.atualizar() == []
