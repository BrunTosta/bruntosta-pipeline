"""Testes sem o jogo (21/11): ficha compartilhada, fatos oficiais de itens e o filtro de repetição.
Rodar: .venv\\Scripts\\python.exe -X utf8 tests\\test_comentaristas_fatos.py"""
import sys
import time
import types as _t
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import conhecimento_lol as kl  # noqa: E402
import partida as pmod  # noqa: E402

AMOSTRA = {  # mesmo formato de https://127.0.0.1:2999/liveclientdata/allgamedata (campos usados)
    "activePlayer": {"riotIdGameName": "BrunTosta", "currentGold": 1320, "level": 13,
                     "championStats": {"currentHealth": 900, "maxHealth": 1800},
                     "fullRunes": {"keystone": {"displayName": "Pressione o Ataque"},
                                   "primaryRuneTree": {"displayName": "Precisão"},
                                   "secondaryRuneTree": {"displayName": "Inspiração"}}},
    "allPlayers": [
        {"riotIdGameName": "BrunTosta", "championName": "Miss Fortune", "team": "ORDER", "position": "BOTTOM",
         "scores": {"kills": 12, "deaths": 4, "assists": 6, "creepScore": 180},
         "items": [{"itemID": 6697, "displayName": "Húbris"}, {"itemID": 3006, "displayName": "Grevas do Berserker"},
                   {"itemID": 6676, "displayName": "A Coletora"}]},
        {"riotIdGameName": "Inimigo1", "championName": "Vayne", "team": "CHAOS", "position": "BOTTOM",
         "scores": {"kills": 5, "deaths": 7, "assists": 2}, "items": [{"itemID": 3153, "displayName": "Lâmina do Rei Destruído"}]},
        {"riotIdGameName": "Aliado1", "championName": "Lux", "team": "ORDER", "position": "UTILITY",
         "scores": {"kills": 1, "deaths": 3, "assists": 14}, "items": []},
    ],
    "events": {"Events": []}, "gameData": {"gameTime": 1500.0},
}


def test_ficha():
    pmod.buscar = lambda: AMOSTRA
    p = pmod.Partida()
    p._auditar = lambda registro: None   # teste não grava auditoria falsa (achado da auditoria de 21/11)
    p.atualizar()
    f = p.ficha()
    assert "Húbris" in f and "A Coletora" in f, f
    assert "Vayne" in f and "Lâmina do Rei Destruído" in f, f
    assert "atualização 16." in f, f
    assert "Pressione o Ataque" in f, f
    print("ficha OK:", f[:220], "...")


def test_fatos():
    casos = {
        "O por que que é bom comprar Ubris? Explica aí": "Húbris",
        "Eu acho que minha bota vai ter que ser de resistência mágica esse jogo": "Passos de Mercúrio",
        "Comprei adaga também, né, para dar velocidade de ataque": "Adaga",
        "vou fazer gume do infinito agora": "Gume do Infinito",
        "fechar isso aqui e merece um corte": None,           # "fechar" não é item
        "Rita, pede pro editor um corte": None,
    }
    for fala, esperado in casos.items():
        fx = kl.fatos_da_fala(fala)
        if esperado:
            assert esperado in fx, (fala, fx)
            assert "abate" not in fx.lower(), fx
        else:
            assert "Item" not in fx, (fala, fx)
    print("fatos OK:", len(casos), "falas reais de 19/11")


def test_sem_repetir():
    import importlib
    cl = importlib.import_module("coach_live")
    obj = _t.SimpleNamespace()
    f1 = cl.Coach.novos_fatos(obj, "por que é bom comprar Ubris")
    f2 = cl.Coach.novos_fatos(obj, "por que é bom comprar Ubris mesmo")
    assert "Húbris" in f1 and f2 == "", (f1, f2)
    print("sem repetir OK")


def test_desfazer_venda():
    """20/11: vender o Anel de Doran e desfazer fazia a Rita dizer 'um Anel de Doran agora?'."""
    import copy
    com = copy.deepcopy(AMOSTRA)
    com["allPlayers"][0]["items"].append({"itemID": 1056, "displayName": "Anel de Doran"})
    sem = copy.deepcopy(AMOSTRA)
    seq = iter([com, sem, com])
    pmod.buscar = lambda: next(seq)
    p = pmod.Partida()
    p._auditar = lambda registro: None
    ev = [t for _ in range(3) for _, t, _ in p.atualizar()]
    assert not any("comprou" in t for t in ev), ev
    print("desfazer venda OK")


if __name__ == "__main__":
    t0 = time.time()
    test_ficha()
    test_fatos()
    test_sem_repetir()
    test_desfazer_venda()
    print(f"todos passaram ({time.time() - t0:.1f} s)")
