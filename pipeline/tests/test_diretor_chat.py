"""Testes do diretor de interação (22/11). Sem áudio, sem rede, sem tocar nos logs reais.
  .venv\\Scripts\\python.exe -m pytest tests\\test_diretor_chat.py -q
"""
import asyncio
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
_TMP = Path(tempfile.mkdtemp(prefix="diretor_teste_"))
os.environ.setdefault("COACH_LIVE_LOG", str(_TMP / "log.json"))        # nunca o entrada/ai_voice_log.json real
os.environ.setdefault("COACH_LIVE_EVENTOS", str(_TMP / "eventos"))
os.environ["COACH_LIVE_TRIO"] = "1"

import diretor_chat as dc  # noqa: E402


class Relogio:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def msg(i, autor, texto, t):
    return {"id": str(i), "autor": autor, "nome": autor, "texto": texto, "t": t}


def novo(rel, evs=None, marcadas=None):
    return dc.DiretorChat(evento=lambda tipo, **k: (evs if evs is not None else []).append((tipo, k)),
                          marcar=lambda i: (marcadas if marcadas is not None else []).append(i), agora=rel)


def test_padrao_atual_fala_cortada_nao_volta():
    """22/12: o Bruno pediu para não insistir ("entra num loop"); o padrão é 1 tentativa."""
    rel = Relogio()
    d = novo(rel)
    d.despachado(msg(1, "Layssa", "oi", rel.t), "rito")
    assert d.resultado("rito", False, "cortada", "Oi") is None


def test_corte_vira_nova_tentativa_pela_outra_ia_e_so_marca_quando_toca(monkeypatch):
    monkeypatch.setattr(dc, "MAX_TENTATIVAS", 3)
    rel, evs, marc = Relogio(), [], []
    d = novo(rel, evs, marc)
    m = msg(1, "Layssa", "Bruno então é ladrão de kill?", rel.t)
    d.despachado(m, "rito")
    rel.t += 2
    r = d.resultado("rito", False, "cortada (o Bruno falou por cima)", "Esse buff")
    assert r and r["retry"] == 1 and r["evitar"] == "rito"
    assert marc == []                                   # NÃO marcou como respondida
    assert d.quem_responde(r, None, "rito") == "gomes"  # vai para o Gomes
    assert not d.pronta(r, rel.t) and d.pronta(r, rel.t + dc.ESPERA_NOVA)
    d.despachado(r, "gomes")
    rel.t += 8
    assert d.resultado("gomes", True, "", "Layssa, ladrão não, oportunista!") is None
    assert marc == ["1"]
    assert any(t == "chat_respondido" for t, _ in evs)


def test_quem_o_espectador_escolheu_continua_com_ele():
    rel = Relogio()
    d = novo(rel)
    m = {**msg(2, "Layssa", "Rita, qual time leva?", rel.t), "retry": 1, "evitar": "rito"}
    assert d.quem_responde(m, "rita", "gomes") == "rito"


def test_depois_do_limite_vira_perdida_com_evento():
    rel, evs = Relogio(), []
    d = novo(rel, evs)
    m = msg(3, "Lucas", "Vc só faz live no YouTube?", rel.t)
    for _ in range(dc.MAX_TENTATIVAS):
        d.despachado(m, "gomes")
        m = d.resultado("gomes", False, "cortado pelo Bruno") or m
    assert d.metricas["perdidas"] == 1
    assert any(t == "chat_perdido" for t, _ in evs)


def test_pedido_que_nunca_voltou_vence_e_volta_para_fila(monkeypatch):
    monkeypatch.setattr(dc, "MAX_TENTATIVAS", 3)
    rel = Relogio()
    d = novo(rel)
    d.despachado(msg(4, "Biri", "qual programa vc usa?", rel.t), "gomes")
    rel.t += dc.EM_CURSO_MAX + 1
    v = d.vencidos()
    assert len(v) == 1 and v[0]["retry"] == 1 and not d.em_curso


def test_agrupa_rajada_do_mesmo_autor_e_textos_iguais():
    rel = Relogio()
    d = novo(rel)
    fila = [msg(5, "Lucas", "apoiando os mais MF*", rel.t), msg(6, "Lucas", "apoiando os", rel.t + 40),
            msg(7, "Ana", "GG", rel.t + 50), msg(8, "Beto", "gg", rel.t + 51), msg(9, "Lucas", "e aí rita?", rel.t + 60)]
    # 6 chega 40 s depois de 5 (fora da rajada); 9 chega 20 s depois de 6 (dentro)
    out = d.agrupar(fila)
    textos = [m["texto"] for m in out]
    assert "apoiando os mais MF*" in textos
    assert any("apoiando os / e aí rita?" == t for t in textos)
    gg = next(m for m in out if m["texto"] == "GG")
    assert gg["outros"] == ["Beto"] and gg["ids"] == ["7", "8"]


def test_pedaco_repetido_da_mesma_rajada_e_absorvido():
    rel = Relogio()
    d = novo(rel)
    out = d.agrupar([msg(10, "Lucas", "apoiando os mais MF*", rel.t), msg(11, "Lucas", "apoiando os", rel.t + 5)])
    assert len(out) == 1 and out[0]["texto"] == "apoiando os mais MF*" and out[0]["ids"] == ["10", "11"]


def test_bruno_leu_em_voz_alta_e_a_rita_respondeu():
    rel, marc = Relogio(), []
    d = novo(rel, marcadas=marc)
    fila = [msg(12, "Layssa", "qual é a passiva da MF?", rel.t)]
    achou = d.bruno_leu("a Layssa perguntou qual é a passiva da MF, Rita", fila)
    assert achou and not d.pronta(fila[0], rel.t + 1)
    feitas = d.rita_respondeu_bruno(fila, "Layssa, a passiva da MF é o Love Tap...")
    assert feitas and marc == ["12"]


def test_parecido_nao_confunde_conversa_qualquer():
    assert not dc.parecido("bora pro dragão agora", "qual é a passiva da MF?")
    assert dc.parecido("ela perguntou quais os dias da live", "quais os dias da live?")


# ---------- harness: o laço REAL do coach (cuidar_youtube), com Rita e Gomes de mentira ----------
class _Alto:
    falando = False


class _Gomes:
    def __init__(self):
        self.gerando, self.falando_ate, self.pedidos, self.contextos = False, 0.0, [], []

    def responder(self, t):
        self.pedidos.append(t)

    def contexto(self, t):
        self.contextos.append(t)


class _Partida:
    dados, gt, eu = None, 0.0, None


def _coach_falso():
    import coach_live as c
    co = c.Coach.__new__(c.Coach)
    co.yt_status = co.yt_status_dito = "ok"
    co.sessao = object()
    co.yt_fila, co.yt_trava = [], threading.Lock()
    co.ultima_yt, co.proximo_yt, co.yt_vistos = 0.0, "rito", set()
    co.partida, co.alto, co.narrador = _Partida(), _Alto(), _Gomes()
    co.rito_gerando, co.ultima_voz_bruno = False, 0.0
    co.comando_ultimo = {}
    co.YT_RESPONDIDAS = _TMP / "respondidas.txt"
    co.diretor = dc.DiretorChat(evento=c.evento, marcar=co._yt_marcar)
    co._diretor_metricas_t = time.time()
    co.rita_pedidos = []

    async def falar_rito(t, folga=None):
        co.rita_pedidos.append(t)
        return True   # 20/12: falar_rito devolve se saiu de verdade

    async def contexto_rito(t):
        pass
    co.falar_rito, co.contexto_rito = falar_rito, contexto_rito
    return c, co


def test_laco_real_resposta_cortada_da_rita_volta_pelo_gomes(monkeypatch):
    monkeypatch.setenv("COACH_LIVE_BARRAMENTO", "0")   # nunca abrir os workers reais num teste
    monkeypatch.setattr(dc, "MAX_TENTATIVAS", 3)
    c, co = _coach_falso()
    monkeypatch.setattr(c, "TRIO", True)   # outro teste pode ter importado o coach_live sem o modo trio
    import types as _t
    monkeypatch.setitem(sys.modules, "chat_youtube", _t.SimpleNamespace(
        ChatYouTube=lambda *a: _t.SimpleNamespace(iniciar=lambda: None)))
    monkeypatch.setitem(sys.modules, "chat_tiktok", _t.SimpleNamespace(
        ChatTikTok=lambda *a: _t.SimpleNamespace(iniciar=lambda: None)))

    async def roteiro():
        tarefa = asyncio.create_task(co.cuidar_youtube())
        co._yt_recebido([{"id": "a1", "autor": "@Layssamenezes", "texto": "Bruno então é ladrão de kill?",
                          "t": time.time()}])
        await asyncio.sleep(2.5)
        assert co.rita_pedidos and "ladrão de kill" in co.rita_pedidos[-1]        # 1ª vez: Rita (rodízio)
        assert "a1" not in co._yt_ja_respondidas()                                 # ainda NÃO respondida
        # a fala do Bruno cortou a Rita: o hook do receber() chamaria isto
        de_novo = co.diretor.resultado("rito", False, "cortada (o Bruno falou por cima)", "Esse buff")
        with co.yt_trava:
            co.yt_fila.append(de_novo)
        await asyncio.sleep(dc.ESPERA_NOVA + 2.5)
        assert co.narrador.pedidos and "ladrão de kill" in co.narrador.pedidos[-1]  # 2ª vez: Gomes
        assert "cortada" in co.narrador.pedidos[-1]
        co.diretor.resultado("gomes", True, "", "Layssa, ladrão não: oportunista!")
        assert "a1" in co._yt_ja_respondidas()
        tarefa.cancel()

    asyncio.run(roteiro())
