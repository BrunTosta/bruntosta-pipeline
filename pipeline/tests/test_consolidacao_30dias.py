"""Testes de regressão da consolidação de 30 dias (18/12/2026):
- Comportamento e gatilhos da Rita (rita_prompt.py, coach_vigia.py)
- Seleção de momentos verticais + clipes.jsonl + bloqueio de tela morta/escura (detetar_jogadas.py)
- Travas B10 de capa, título e descrição sem spoiler/placar/sininho (textos.py)
- Trava dura de publicação bloqueando críticas pendentes e ausência de aprovação técnica (publicar_youtube.py)
- Reconciliação read-only do canal vs CSV local (sincronizar_canal.py)
"""
import json
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))

import coach_vigia  # noqa: E402
import rita_prompt  # noqa: E402
import sincronizar_canal as SC  # noqa: E402
import textos as TX  # noqa: E402


def test_rita_prompt_orientada_a_conflito_e_clipar_silencioso():
    p = rita_prompt.RITA
    assert "chame clipar EM SILÊNCIO" in p
    assert "CRIAR TENSÃO ANTES DO LANCE" in p
    assert "MESMO sem ele dizer \"Rita\"" in p
    assert "NUNCA puxe entrevista longa em farm parado" in p


def test_coach_vigia_desliga_gomes_e_liga_visao_de_lances_por_padrao(monkeypatch, tmp_path):
    monkeypatch.delenv("COACH_LIVE_TRIO", raising=False)
    monkeypatch.delenv("COACH_LIVE_LANCES_TELA", raising=False)
    capturado = {}

    def fake_popen(cmd, **kw):
        capturado["env"] = kw["env"]
        class Dummy:
            pass
        return Dummy()

    monkeypatch.setattr(coach_vigia, "LOGS", tmp_path)
    monkeypatch.setattr(coach_vigia.subprocess, "Popen", fake_popen)
    coach_vigia.abrir_coach()
    assert capturado["env"]["COACH_LIVE_TRIO"] == "0"
    assert capturado["env"]["COACH_LIVE_LANCES_TELA"] == "1"


def test_embalagem_b10_aprova_vencedor_e_barra_erros_reais_da_semana():
    # Vencedor real da semana (343 views): conflito aberto + minha IA + capa curta sem repetir título + pergunta na linha 1
    ok = TX.validar_embalagem_b10(
        titulo="Eu tava 9/0 de Veigar ADC… e minha IA de coach mudou de ideia",
        texto_capa="NÃO CONTA?!",
        descricao="Ia na torre ou recuava?\nPartida real na SoloQ EUW com a Rita comentando ao vivo.",
        short=False,
    )
    assert ok == [], ok

    # Erro real de ontem (11 views): sem IA no título + spoiler de vitória
    p_spoiler = TX.validar_embalagem_b10(
        titulo="A partida perfeita e a pior partida do meu Veigar ADC... e as duas terminaram em vitória",
        texto_capa="DÁ O B!",
        descricao="Jogando duas partidas seguidas.",
        short=False,
    )
    assert any("spoiler" in x for x in p_spoiler), p_spoiler
    assert any("sem 'minha IA'" in x for x in p_spoiler), p_spoiler

    # Erro real de hoje (8 views): placar entre parênteses "(17 kills, 11 mortes)"
    p_kda = TX.validar_embalagem_b10(
        titulo="Pedi pra minha IA de coach clipar a jogada… (17 kills, 11 mortes)",
        texto_capa="CLIPA ISSO!",
        descricao="Troll ou azar?",
        short=False,
    )
    assert any("parênteses" in x for x in p_kda), p_kda
    assert any("repete" in x for x in p_kda), p_kda  # "clipa" / "clipar" ou >3 palavras se repetir

    # Erro do lote 15/12: capa > 3 palavras + repetição + "ativa o sininho"
    p_capa = TX.validar_embalagem_b10(
        titulo="Minha IA de coach errou com 45k de dano",
        texto_capa="45K COM A IA ERRANDO",
        descricao="Se inscreve e ativa o sininho!",
        short=False,
    )
    assert any("máximo B10 = 3 palavras" in x for x in p_capa), p_capa
    assert any("repete" in x for x in p_capa), p_capa
    assert any("viola B6" in x for x in p_capa), p_capa


def test_detetar_jogadas_prioriza_clipe_rita_e_bloqueia_tela_escura(monkeypatch, tmp_path):
    # Simula módulos pesados de vídeo (cv2/librosa/scenedetect) caso não instalados no ambiente mínimo de CI
    for mod in ("cv2", "librosa", "scenedetect", "ler_kda"):
        if mod not in sys.modules:
            import types
            m = types.ModuleType(mod)
            if mod == "scenedetect":
                m.ContentDetector = object
                m.detect = lambda *a, **k: []
            sys.modules[mod] = m
    import detetar_jogadas as DJ

    n = 400  # 200 s (PASSO = 0.5)
    excesso = np.zeros(n)
    onset = np.zeros(n)
    movimento = np.full(n, 3.5)
    saturacao = np.full(n, 85.0)
    cenas = np.zeros(n)
    em_jogo = np.ones(n, dtype=bool)
    morto = np.zeros(n, dtype=bool)

    # Momento 1 (aos 110 s): marcado pela Rita em clipes.jsonl, com boa ação e tela clara -> apto_short=True e top 1
    clipes = [{"ini": 100.0, "fim": 118.0, "seg": 112.0, "o_que": "vida baixa 7% -> ignorou call de dar B", "tipo": "conflito_rita"}]
    # Momento 2 (aos 160 s): barulho alto no jogo mas janela do jogo preta (saturacao=5, movimento=0.3) -> apto_short=False
    excesso[318:324] = 12.0
    movimento[305:335] = 0.3
    saturacao[305:335] = 5.0

    moms = DJ.encontrar_momentos(excesso, onset, movimento, cenas, em_jogo, morto, 200.0,
                                 saturacao=saturacao, clipes=clipes)
    m_rita = next((m for m in moms if m.get("clipe_rita")), None)
    assert m_rita is not None and m_rita["apto_short"] is True
    m_escuro = next((m for m in moms if 155 <= m["pico_s"] <= 165), None)
    if m_escuro:
        assert m_escuro["apto_short"] is False
        assert "escura/preta" in (m_escuro["motivo_nao_short"] or "")


def test_trava_publicar_youtube_bloqueia_critica_pendente_e_falta_de_tecnica(monkeypatch, tmp_path):
    import publicar_youtube as PY
    import producao as PR

    est = tmp_path / "estudio"
    (est / "MASTER_teste").mkdir(parents=True)
    # Sem tecnica.json aprovado e com 1 crítica pendente em tratamento.json
    (est / "MASTER_teste" / "tratamento.json").write_text(json.dumps({
        "video": "MASTER_teste",
        "itens": [{"origem": "gemini", "critica": "Tempo morto 01:43", "decisao": "pendente", "motivo": ""}]
    }), encoding="utf-8")
    monkeypatch.setattr(PR, "EST", est)
    monkeypatch.setattr(PY, "ja_enviados", lambda: {})

    lote = {
        "data": "2026-12-18",
        "itens": [{
            "tipo": "longo",
            "ficheiro": "saida/MASTER_teste.mp4",
            "titulo": "Eu tava 9/0 de Veigar ADC… e minha IA de coach mudou de ideia",
            "texto_capa": "NÃO CONTA?!",
            "descricao": "Ia na torre ou recuava?\nJogo real.",
        }]
    }
    probs = PY._travas_qualidade_e_b10(lote)
    assert any("sem aprovação técnica 1080p60" in p for p in probs), probs
    assert any("crítica pendente" in p for p in probs), probs


def test_sincronizar_canal_detecta_live_curta_duplicada_e_divergencia_csv():
    remotos = [
        {"video_id": "MiySgvNdDYs", "titulo": "Perdi com QUASE 60K DE DANO", "descricao": "", "publicado_em": "2026-12-10",
         "privacidade": "public", "duracao_s": 1002, "tipo": "longo", "views": 141, "comentarios": 0},
        {"video_id": "llR5yEqZUUk", "titulo": "LIVE TESTE", "descricao": "", "publicado_em": "2026-12-09",
         "privacidade": "public", "duracao_s": 37, "tipo": "live", "views": 6, "comentarios": 0},
        {"video_id": "vnXYNSHgOMs", "titulo": "LIVE TESTE", "descricao": "", "publicado_em": "2026-12-09",
         "privacidade": "public", "duracao_s": 4200, "tipo": "live", "views": 14, "comentarios": 0},
    ]
    csv_local = [{"video_id": "MiySgvNdDYs", "privacidade_real": "private", "titulo": "Perdi com QUASE 60K DE DANO"}]
    r = SC.reconciliar(remotos, csv_local)
    assert len(r["divergencias"]) == 1 and r["divergencias"][0]["yt_privacidade"] == "public"
    assert any("LIVE CURTA/QUEBRADA" in a for a in r["alertas_funil"])
    assert any("TÍTULO DUPLICADO" in a for a in r["alertas_funil"])
    assert any("SEM COMENTÁRIO" in a for a in r["alertas_funil"])
