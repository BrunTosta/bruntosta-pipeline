"""18/12: testes dos Blocos 3, 4 e 5 (detetor de jogadas, trava B10, publicação, sons)."""
import json
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import detetar_jogadas as dj  # noqa: E402
import textos  # noqa: E402


# ---------------------------------------------------------------- Bloco 3

def test_clipes_da_rita_converte_hora_em_segundo_do_video(tmp_path):
    arq = tmp_path / "clipes.jsonl"
    arq.write_text("\n".join(json.dumps(c) for c in [
        {"hora": "2026-12-12T16:21:45", "de_s_atras": 30, "ate_s_depois": 5, "o_que": "double"},
        {"hora": "2026-12-12T16:10:00", "de_s_atras": 30, "ate_s_depois": 5, "o_que": "antes da gravação"},
        {"hora": "2026-12-12T16:30:00", "tipo": "conflito_rita", "de_s_atras": 28, "ate_s_depois": 6, "o_que": "x"},
    ]), encoding="utf-8")
    c = dj.clipes_da_rita("2026-12-12 16-12-41.mp4", 3600, arq)
    assert [x["t_s"] for x in c] == [544.0, 1039.0]
    assert c[0]["de_s"] == 514.0 and c[0]["ate_s"] == 549.0
    assert c[1]["tipo"] == "conflito_rita" and c[1]["de_s"] == 1011.0


def test_clipes_da_rita_sem_padrao_de_nome():
    assert dj.clipes_da_rita("video_qualquer.mp4", 100) == []


def _base(n):
    z = np.zeros(n)
    em_jogo = np.ones(n, bool)
    return z, em_jogo


def test_pos_morte_guarda_6s_e_saida_da_fonte_15s():
    n = 2000
    excesso, em_jogo = _base(n)
    morto = np.zeros(n, bool)
    morto[1000:1060] = True          # 30 s morto (500–530 s)
    excesso[1004:1008] = 10          # bronca da Rita a 2 s da morte: fica
    excesso[1040:1044] = 10          # espera cinza a 20 s: suprimida
    excesso[1070:1074] = 10          # 5 s depois de renascer: suprimido (saída da fonte)
    excesso[1200:1204] = 10          # lance normal
    m = dj.encontrar_momentos(excesso, np.zeros(n), np.full(n, 3.0), np.zeros(n), em_jogo, morto, n * dj.PASSO)
    picos = sorted(x["pico_s"] for x in m)
    assert any(500 <= p <= 506 for p in picos)
    assert not any(515 <= p <= 525 for p in picos)
    assert not any(530 <= p <= 545 for p in picos)
    assert any(598 <= p <= 604 for p in picos)


def test_clipe_da_rita_vira_momento_mesmo_sem_barulho():
    n = 2000
    excesso, em_jogo = _base(n)
    clipes = [{"t_s": 700.0, "de_s": 670.0, "ate_s": 705.0, "tipo": "clipe", "o_que": "Rita marcou"}]
    m = dj.encontrar_momentos(excesso, np.zeros(n), np.full(n, 3.0), np.zeros(n), em_jogo, np.zeros(n, bool),
                              n * dj.PASSO, clipes=clipes)
    assert m and m[0]["clipe_rita"]["o_que"] == "Rita marcou"


def test_voz_so_conta_com_movimento():
    n = 2000
    excesso, em_jogo = _base(n)
    voz = np.zeros(n)
    voz[600:604] = 20       # conversa com tela parada
    voz[1400:1404] = 20     # fala com movimento
    mov = np.full(n, 3.0)
    mov[560:640] = 0.2
    m = dj.encontrar_momentos(excesso, np.zeros(n), mov, np.zeros(n), em_jogo, np.zeros(n, bool), n * dj.PASSO, voz=voz)
    picos = [x["pico_s"] for x in m]
    assert any(698 <= p <= 704 for p in picos)
    assert not any(298 <= p <= 304 for p in picos)


def test_aptidao_short_jogo_preto_e_tela_parada():
    n = 200
    sat, mov = np.full(n, 100.0), np.full(n, 3.0)
    ok = dj.aptidao_short({"inicio_s": 10, "fim_s": 30}, sat, mov)
    assert ok["apto_short"] is True
    sat[0:100] = 5
    preto = dj.aptidao_short({"inicio_s": 10, "fim_s": 30}, sat, mov)
    assert preto["apto_short"] is False and "preto" in preto["motivo_nao_apto"]
    mov[120:180] = 0.3
    parado = dj.aptidao_short({"inicio_s": 65, "fim_s": 85}, np.full(n, 100.0), mov)
    assert parado["apto_short"] is False and "parada" in parado["motivo_nao_apto"]


# ---------------------------------------------------------------- Bloco 4

def test_b10_passa_titulo_que_funcionou():
    t = "Eu tava 9/0 de Veigar ADC… e minha IA de coach mudou de ideia"
    assert textos.validar_embalagem_b10(t, "TRAIU?", "A IA mudou de ideia no meio.\nVocê confiava nela?") == []


def test_b10_barra_spoiler_placar_e_falta_de_ia():
    p = textos.validar_embalagem_b10("Joguei 2 partidas e as duas terminaram em vitória (17 kills, 11 mortes)")
    assert any("spoiler" in x for x in p)
    assert any("parênteses" in x for x in p)
    assert any("sem a IA" in x for x in p)


def test_b10_capa_e_descricao():
    p = textos.validar_embalagem_b10("Minha IA mandou eu clipar tudo", "CLIPA ISSO AGORA MESMO",
                                     "Linha 1\nLinha 2\nativa o sininho")
    assert any("4 palavras" in x for x in p)
    assert any("repete" in x and "clipa" in x for x in p)
    assert any("sininho" in x for x in p)
    assert any("pergunta" in x for x in p)


def test_b10_short_nao_exige_ia():
    assert textos.validar_embalagem_b10("Dei o B na hora certa #Shorts", "", "", "short") == []


def test_kda_parenteses_pega_formato_por_extenso():
    assert textos.KDA_PARENTESES.search("Veigar (17 kills, 11 mortes)")
    assert textos.KDA_PARENTESES.search("Veigar (11/3/7)")
    assert not textos.KDA_PARENTESES.search("Veigar (de novo)")


def test_publicar_bloqueia_lote_novo_sem_tecnica(monkeypatch):
    import producao
    import publicar_youtube as pub
    monkeypatch.setattr(producao, "exigir_para_lote", lambda lote: None)
    monkeypatch.setattr(pub, "ja_enviados", lambda: {})
    lote = {"data": "2026-12-19", "itens": [{"ficheiro": "saida/NAO_EXISTE_teste_b10.mp4", "tipo": "longo",
                                             "titulo": "Veigar ADC carregando", "descricao": "sem pergunta"}]}
    faltas = pub.faltas_b10(lote)
    assert any("tecnica.json" in f for f in faltas)
    assert any("B10" in f for f in faltas)
    assert pub.faltas_b10({"data": "2026-12-10", "itens": lote["itens"]}) == []


# ---------------------------------------------------------------- Bloco 5

def test_freeze_click_tem_regra_e_som():
    import sfx_manager as s
    x, origem = s.som("freeze_click")
    assert x is not None and x.shape[1] == 2
    assert s.eventos([("ON_FREEZE_CIRCLE", 1.0, {})]) == [("freeze_click", 1.0, -2.0)]


def test_sincronizar_canal_duracao_iso():
    import sincronizar_canal as sc
    assert sc.segundos("PT1H2M3S") == 3723
    assert sc.segundos("PT45S") == 45
    assert sc.segundos("") == 0
