"""coach_cs.py — 22/11: abre a Rita e o Gomes no COUNTER-STRIKE 2, sem mudar nada no coach_live.py.

Troca a fonte dos dados (partida.py do LoL → partida_cs.py, Game State Integration oficial do CS2) e diz para os dois
que o jogo de hoje é CS2. Todo o resto (vozes, chat do YouTube, diretor do chat, conversa livre) é o mesmo coach.
Abrir: "Iniciar Rita + Gomes CS.bat" (ou .venv\\Scripts\\python.exe coach_cs.py com as mesmas variáveis do .bat).
"""
import os
import sys

os.environ.setdefault("COACH_LIVE_CHAT", "0")      # leitor do chat do LoL (OCR da tela) não faz sentido no CS
os.environ.setdefault("COACH_LIVE_SELECAO", "0")   # seleção de campeões do cliente do LoL idem

import partida_cs  # noqa: E402

sys.modules["partida"] = partida_cs                 # o coach_live faz "from partida import Partida"

import coach_live as c  # noqa: E402

CS_BLOCO = """

HOJE O JOGO É COUNTER-STRIKE 2 (22/11, regra dura, vale mais que qualquer menção a LoL acima):
- CS2 é FPS 5x5 por rodadas: tempo de compra, economia (dinheiro, eco, force buy, full buy), bomba (plantar/desarmar),
  lados CT e TR, troca de lado no meio do jogo, armas (AK-47, M4, AWP, Deagle, pistolas, granadas, smoke, flash, molotov).
- Gíria de CS BR: kill, headshot (HS), "tapou", ace, clutch, 1v2, eco, full buy, rush B, "dropa uma arma", entry, lurker.
- Não fale de campeão, rota, runa, item, farm, Rift, Dragão ou Barão: nada disso existe no CS. Se o Bruno ou o chat
  falar de LoL, tudo bem conversar, mas a partida de agora é de CS2.
- Os fatos da partida vêm SÓ das mensagens [JOGO CS2 ...] e da ferramenta estado_da_partida (dados oficiais do jogo).
  O jogo NÃO diz quem matou o Bruno, nem a posição dos inimigos, nem o que os outros fizeram: não invente.
- Compra: só opine com o dinheiro que veio nos dados; não invente preço de arma que você não tem certeza."""

_TROCAS = [
    ("de e-sports de League of Legends", "de e-sports de Counter-Strike 2"),
    ("numa partida de League of Legends", "numa partida de Counter-Strike 2"),
    ("transmissão brasileira de League of Legends, no estilo CBLOL", "transmissão brasileira de Counter-Strike 2"),
    ("coach de League of Legends de alto elo (Diamante+)", "coach de Counter-Strike 2 experiente"),
    ("gíria de LoL BR (kill, double kill, farm, gank, dar B, ult, flash, solo queue, ranked)",
     "gíria de CS BR (kill, headshot, ace, clutch, eco, full buy, rush B)"),
    ("gíria de LoL BR (kill, gank, ult, flash, Dragão, Barão, torre, inibidor)",
     "gíria de CS BR (kill, headshot, ace, clutch, bomba, eco)"),
]

for _nome in ("SISTEMA", "GOMES_SISTEMA", "NARRADOR_SISTEMA", "CLAUDE_SISTEMA", "TRIO_RITA"):
    _txt = getattr(c, _nome, None)
    if isinstance(_txt, str):
        for _a, _b in _TROCAS:
            _txt = _txt.replace(_a, _b)
        setattr(c, _nome, _txt + ("" if _nome == "TRIO_RITA" else CS_BLOCO))   # TRIO_RITA entra dentro do SISTEMA
c.REGRA_LOL = ""                                   # regra de itens/runas do LoL

if __name__ == "__main__":
    import asyncio
    import socket
    _TRAVA = socket.socket()
    try:
        _TRAVA.bind(("127.0.0.1", 47998))           # a mesma trava do coach_live: nunca dois coaches juntos
    except OSError:
        sys.exit("O coach já está aberto (janela \"Rito Gomes\"). Feche ele antes de abrir o do CS.")
    c._TRAVA = _TRAVA                                # o coach_live confere a trava dele; ela já é nossa
    if not c.GEMINI_KEY:
        sys.exit("ERRO: falta a variável GEMINI_API_KEY.")
    print(">>> Rita e Gomes no modo COUNTER-STRIKE 2", flush=True)
    try:
        asyncio.run(c.Coach().rodar())
    except KeyboardInterrupt:
        print("\n>>> Coach encerrado.")
