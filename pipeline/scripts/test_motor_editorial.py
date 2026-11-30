"""Testes do motor editorial (F5, 14/11). Rodar: .venv\\Scripts\\python.exe scripts\\test_motor_editorial.py [--real]
Os testes unitários usam dados sintéticos (sem vídeo). --real roda o T0: os detectores têm de achar os defeitos JÁ CONHECIDOS nas prévias A e B
(tela preta de ~3 s na A; ~15 s de TAB somados na B) sem confundir a tela de morte com placar.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motor_detectores as D  # noqa: E402
import motor_editorial as M  # noqa: E402

PASTA = Path(__file__).resolve().parent.parent
feitos = []


def teste(f):
    feitos.append(f)
    return f


@teste
def intervalos_basico():
    m = [0, 1, 1, 1, 0, 1, 0, 0, 1, 1, 1, 1]
    assert D.intervalos(m, 1.0, 3.0, t0=10) == [(11.0, 14.0), (18.0, 22.0)]
    assert D.intervalos([False] * 5, 1.0, 1.0) == []


@teste
def tela_preta_exige_duracao_minima():
    luma = np.full(100, 60.0)
    luma[10:16] = 3.0       # 0,6 s de preto a 10 fps -> detecta
    luma[40:43] = 3.0       # 0,3 s -> ignora (corte de transição)
    r = D.tela_preta(luma, 0.1)
    assert len(r) == 1 and abs(r[0][0] - 1.0) < 1e-6 and abs(r[0][1] - 1.6) < 1e-6, r


@teste
def placar_nao_confunde_morte_nem_escuridao():
    e = np.full(200, 0.05)
    l = np.full(200, 60.0)
    e[20:60] = 0.68          # TAB real de 4 s
    e[100:140] = 0.35        # tela de morte (0,30-0,37): não é TAB
    e[160:200] = 0.9
    l[160:200] = 5.0         # tela preta: não é TAB
    r = D.placar_aberto(e, l, 0.1)
    assert [(a, b) for a, b, _ in r] == [(2.0, 6.0)], r


@teste
def placar_funde_quadro_de_transicao_e_respeita_fim_do_jogo():
    e = np.full(120, 0.05)
    l = np.full(120, 60.0)
    e[10:40] = 0.7
    e[40:42] = 0.1           # 0,2 s de quebra
    e[42:70] = 0.7
    r = D.placar_aberto(e, l, 0.1)
    assert len(r) == 1 and r[0][0] == 1.0 and r[0][1] == 7.0, r
    e[90:120] = 0.7          # depois do fim do jogo (tela de derrota): ignora
    assert len(D.placar_aberto(e, l, 0.1, fim_jogo=8.0)) == 1


@teste
def monotonia_respeita_eventos_e_voz():
    n = 600                  # 60 s a 10 fps
    mov = np.full(n, 0.5)
    mov[:100] = 5.0          # primeiros 10 s com movimento alto
    voz = np.zeros(n, dtype=bool)
    voz[300:330] = True      # 3 s de voz no meio
    r = D.monotonia(mov, voz, [], 0.1, minimo=10.0, percentil=45, suavizar_s=0.5)
    assert all(not (a < 33 and b > 30) for a, b, _ in r), r          # a voz quebra a monotonia
    r2 = D.monotonia(mov, np.zeros(n, dtype=bool), [40.0], 0.1, minimo=10.0, suavizar_s=0.5)
    assert all(not (a <= 40 <= b) for a, b, _ in r2), r2              # evento a ±10 s também


@teste
def silencios_e_problemas_de_audio():
    voz = np.ones(400, dtype=bool)
    voz[100:300] = False     # 20 s sem voz a 10 fps
    assert [(a, b) for a, b, _ in D.silencios(voz, 0.1, minimo=15.0)] == [(10.0, 30.0)]
    mix = np.full(200, -20.0)
    pico = np.full(200, 0.3)
    # noise gate: -180 dB fora da fala, -25 dB na fala; a transição gate fechado -> aberto NÃO é "salto de volume" nem "mic mudo"
    gate = np.where(np.arange(200) % 40 < 10, -25.0, -180.0)
    assert [i["tipo"] for _, _, i in D.problemas_audio(gate, pico, mix, 0.25)] == [], "noise gate não pode virar problema"
    # microfone realmente mudo (nunca passa de -70 dB) com o jogo audível: um aviso global
    mudo = np.full(200, -180.0)
    r = D.problemas_audio(mudo, pico, mix, 0.25)
    assert [i["tipo"] for _, _, i in r] == ["mic_mudo_global"], r
    # estouro e salto real (gate aberto nos dois lados)
    pico[10:14] = 1.0
    mic = np.full(200, -30.0)
    mic[100] = -62.0         # queda de 32 dB entre dois passos com gate aberto
    tipos = [i["tipo"] for _, _, i in D.problemas_audio(mic, pico, mix, 0.25)]
    assert "estouro" in tipos and "salto_de_volume" in tipos and "mic_mudo_global" not in tipos, tipos


@teste
def fracao_coberta():
    assert abs(D.fracao_coberta(0, 10, [(2, 4, {}), (8, 20, {})]) - 0.4) < 1e-9
    assert D.fracao_coberta(5, 5, [(0, 9, {})]) == 0.0


@teste
def lexico_acha_termos_sem_acento_e_sem_falso_positivo():
    lex = M.lexico()
    assert "caramba" in M.achar_termos("Caramba, mano, que isso!", lex["exclamacao"])
    assert "que isso" in M.achar_termos("Caramba, mano, que isso!", lex["exclamacao"])
    assert M.achar_termos("a gente gostou do jogo", lex["exclamacao"]) == []        # 'gg' não casa dentro de outra palavra
    assert "kkk" in M.achar_termos("kkkkkk que burro", lex["humor_erro"])
    assert "what the fuck" in M.achar_termos("Mano, what the fuck?", lex["palavrao"])


@teste
def agrupar_e_primeiros():
    ev = [{"tipo": "kill_time", "t": 10, "det": {}}, {"tipo": "kill_time", "t": 20, "det": {}}, {"tipo": "kill_time", "t": 100, "det": {}},
          {"tipo": "estrutura", "t": 101, "det": {"tipo": "TOWER_BUILDING"}}, {"tipo": "monstro", "t": 300, "det": {"monstro": "BARON_NASHOR"}}]
    g = M.agrupar(ev, 20)
    assert [len(x) for x in g] == [2, 2, 1], [len(x) for x in g]
    assert M.primeiros(ev) == {0, 3, 4}                                                # 1.ª kill, 1.ª torre, 1.º Barão


@teste
def config_desligada_por_padrao():
    assert M.ligado() is False


@teste
def score_sobe_com_stakes_e_cai_com_penalidade():
    """Cena com objetivo grande + luta vale mais que a mesma cena sem objetivo; TAB e tela preta só podem reduzir."""
    class C:
        pass
    c = C()
    c.cfg = M.cfg()
    c.lex = M.lexico()
    c.off, c.dur_jogo, c.ini_rec, c.fim_rec = 100.0, 2000.0, 100.0, 2100.0
    c.ouro_t, c.ouro_d = np.array([0, 1200, 2400.0]), np.array([0, -1000.0, 2000.0])
    c.extra = {"placar_kills": [{"t": 1000.0 + i, "meu_time": i + 1, "inimigo": 0} for i in range(5)], "pior_momento": {"min": 20.0}, "final": {"min": 40.0}}
    c.segs, c.sinais = [], None
    fake = lambda ev: {"ini": 1100.0, "fim": 1130.0, "eventos": ev, "tem_primeiro": False}
    baron = [{"tipo": "monstro", "t": 1110.0, "det": {"monstro": "BARON_NASHOR", "nossa": True}}]
    det0 = {"placar_aberto": [], "tela_preta": [], "monotonia": []}
    m_obj = M.calcular(c, fake(baron), det0)
    m_sem = M.calcular(c, fake([]), det0)
    assert m_obj["score"] > m_sem["score"], (m_obj["score"], m_sem["score"])
    m_pen = M.calcular(c, fake(baron), {"placar_aberto": [(1100.0, 1130.0, {})], "tela_preta": [(1100.0, 1115.0, {})], "monotonia": []})
    assert m_pen["score"] < m_obj["score"] and m_pen["penalidades"]["placar_aberto"] > 0


@teste
def papeis_unicos_climax_e_virada():
    class C:
        pass
    c = C()
    c.cfg, c.off, c.dur_jogo = M.cfg(), 0.0, 2000.0
    base = {"features": {"humor": 0, "reacao": 0, "envolvimento": 0, "stakes": 0.8, "tensao": 0.5, "swing": 0.1}, "multikill": [], "kb": 0, "w_obj": 0.6,
            "kills_time": 4, "nexus": False, "virada": False, "climax": True, "score": 50.0}
    av = [{"cena": {"ini": 1700.0 + i, "fim": 1730.0 + i}, "m": dict(base, score=50.0 + i, papel="clímax")} for i in range(3)]
    M.refinar_papeis(c, av)
    papeis = sorted(x["m"]["papel"] for x in av)
    assert papeis.count("clímax") == 1 and papeis.count("tensão de objetivo") == 2, papeis
    assert next(x for x in av if x["m"]["papel"] == "clímax")["m"]["score"] == 52.0            # fica o de maior score


def real():
    import motor_sinais as S
    ok = True
    st = S.estatisticas_video(PASTA / "saida" / "experimentos" / "previa_A_metodo_atual.mp4", 0, 100)
    preta = [(a, b) for a, b, _ in D.tela_preta(st["luma"], st["passo"])]
    tab_a = D.placar_aberto(st["escuro_centro"], st["luma"], st["passo"])
    print("A: tela preta", preta, "· TAB", [(a, b) for a, b, _ in tab_a])
    ok &= len(preta) == 1 and 2.5 <= preta[0][1] - preta[0][0] <= 3.5 and not tab_a
    st = S.estatisticas_video(PASTA / "saida" / "experimentos" / "previa_B_narrativa.mp4", 0, 100)
    tab = [(a, b) for a, b, _ in D.placar_aberto(st["escuro_centro"], st["luma"], st["passo"])]
    tot = sum(b - a for a, b in tab)
    print("B: TAB", tab, f"= {tot:.1f} s")
    ok &= 12.0 <= tot <= 18.0 and not any(7.0 <= a <= 12.0 for a, b in tab)      # ~15 s somados; a tela de morte (7-12 s) não conta
    return ok


if __name__ == "__main__":
    falhas = 0
    for f in feitos:
        try:
            f()
            print("ok  ", f.__name__)
        except AssertionError as e:
            falhas += 1
            print("FALHA", f.__name__, e)
    if "--real" in sys.argv:
        r = real()
        print("T0 real:", "ok" if r else "FALHA")
        falhas += 0 if r else 1
    print(f"{len(feitos) - (falhas if '--real' not in sys.argv else max(0, falhas - 0))} testes unitários; falhas: {falhas}")
    sys.exit(1 if falhas else 0)
