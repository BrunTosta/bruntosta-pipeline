"""21/11 — correção da auditoria: a geração MUDA da Rita (o Bruno chamou o Gomes) não pode travar o chão livre do Gomes,
e uma resposta legítima da Rita continua segurando o Gomes (sem falas por cima). Sem rede: simula as mensagens do Gemini."""
import asyncio
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import coach_live as cl  # noqa: E402


class Alto:
    def __init__(self):
        self.falando, self.tocados = False, []

    def tocar(self, x):
        self.tocados.append(x)

    def calar(self):
        pass


def msg(**sc):
    base = dict(interrupted=False, output_transcription=None, input_transcription=None, model_turn=None, turn_complete=False)
    base.update(sc)
    return NS(session_resumption_update=None, go_away=False, tool_call=None, server_content=NS(**base))


def audio(n=3):
    return msg(model_turn=NS(parts=[NS(inline_data=NS(data=b"\x00\x01" * 2400)) for _ in range(n)]))


def ouvir(txt):
    return msg(input_transcription=NS(text=txt))


def dizer(txt):
    return msg(output_transcription=NS(text=txt))


class Sessao:
    """Entrega as mensagens; depois de cada uma, o teste registra o estado (chão livre do Gomes, Rita gerando)."""

    def __init__(self, msgs, coach, estados):
        self.msgs, self.coach, self.estados = msgs, coach, estados

    async def receive(self):
        for m in self.msgs:
            if callable(m):              # passo especial do teste (ex.: o tempo passou)
                m(self.coach)
                continue
            yield m
            await asyncio.sleep(0)
            self.estados.append((self.coach.rito_gerando, self.coach.narrador.chao_livre()))
        raise asyncio.CancelledError


class Narrador(cl.Gomes):
    def __init__(self, coach):
        self.coach, self.fila, self.gerando, self.falando_ate = coach, asyncio.Queue(), False, 0.0
        self.respostas = []

    def responder(self, texto):
        self.respostas.append(texto)

    def contexto(self, texto):
        pass


def coach():
    cl.Alto = Alto
    c = cl.Coach()
    c.narrador = Narrador(c)
    c.ultima_voz_bruno = time.time() - 5          # o Bruno já parou de falar (o chão só depende da Rita)
    return c


def rodar(c, msgs):
    estados = []
    c.sessao = Sessao(msgs, c, estados)
    cl.TRIO = True
    cl.evento = lambda *a, **k: None
    try:
        asyncio.run(c.receber())
    except (asyncio.CancelledError, BaseException) as e:
        if not isinstance(e, (asyncio.CancelledError, KeyboardInterrupt)) and type(e).__name__ != "CancelledError":
            raise
    return estados


class GomesPrioridade(unittest.TestCase):
    def setUp(self):
        self._prio = cl.GOMES_PRIORIDADE

    def tearDown(self):
        cl.GOMES_PRIORIDADE = self._prio

    def test_chamou_gomes_geracao_muda_nao_trava(self):
        cl.GOMES_PRIORIDADE = True
        c = coach()
        est = rodar(c, [ouvir("Ô Gomes, o que você acha"), dizer("Bruno, acho que"), audio(), dizer(" você devia recuar agora"),
                        audio(), msg(turn_complete=True)])
        self.assertTrue(all(livre for _, livre in est), f"o Gomes ficou travado: {est}")
        self.assertEqual(c.alto.tocados, [], "a Rita tocou áudio mesmo com o Gomes chamado")

    def test_antes_da_correcao_travava(self):
        cl.GOMES_PRIORIDADE = False                  # comportamento antigo: confirma que o teste pega o bug
        c = coach()
        est = rodar(c, [ouvir("Ô Gomes, o que você acha"), dizer("Bruno, acho que"), audio(), msg(turn_complete=True)])
        self.assertIn(False, [livre for _, livre in est])

    def test_resposta_legitima_da_rita_segura_o_gomes(self):
        cl.GOMES_PRIORIDADE = True
        c = coach()
        est = rodar(c, [ouvir("Rita, vale a pena ir no dragão agora"), dizer("Vale sim, Bruno, o time inimigo"), audio(),
                        dizer(" tá sem o caçador e sem visão"), audio(), msg(turn_complete=True)])
        self.assertIn((True, False), est, "a Rita respondendo tem que segurar o Gomes (sem falas por cima)")
        self.assertTrue(c.alto.tocados, "a resposta legítima da Rita não tocou")

    def test_turno_mudo_zera_no_fim(self):
        cl.GOMES_PRIORIDADE = True
        c = coach()
        rodar(c, [ouvir("Gomes, fala aí"), audio(), msg(turn_complete=True)])
        self.assertFalse(c.turno_mudo)
        self.assertFalse(c.rito_gerando)

    def test_chamou_os_dois_rita_continua_respondendo(self):
        cl.GOMES_PRIORIDADE = True
        c = coach()
        est = rodar(c, [ouvir("Rita Gomes, e aí"), dizer("E aí, Bruno, bora pra cima"), audio(), dizer(" que a rota tá livre"),
                        audio(), msg(turn_complete=True)])
        self.assertFalse(c.turno_mudo)
        self.assertIn((True, False), est)


class RitaNaoFicaMuda(unittest.TestCase):
    def test_chamou_gomes_e_depois_fala_com_a_rita_no_mesmo_turno(self):
        """21/11 23:50 na live: o Gemini juntou 'né, Gomes?' e '...e a Rita?' num turno só e a Rita ficou 67 s muda."""
        cl.GOMES_PRIORIDADE = True
        c = coach()
        def passaram_7s(co):
            co.silenciar_rito_ate = time.time() - 1
        rodar(c, [ouvir("Ah, isso aí é o de sempre, né, Gomes?"), passaram_7s, ouvir(" E a Rita, como que ela tá?"),
                  dizer("Tô ótima, Bruno, o Gomes que é dramático"), audio(), msg(turn_complete=True)])
        self.assertTrue(c.alto.tocados, "a Rita continuou muda depois dos 6 s")


if __name__ == "__main__":
    unittest.main(verbosity=2)
