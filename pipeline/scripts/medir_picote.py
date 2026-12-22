"""10/12: mede o "picote" da voz da Rita sem partida.

Pede ao Gemini Live (mesmo modelo e voz do coach) uma fala longa, anota a hora em que cada pedaço de áudio chega
e simula o alto-falante do coach: quantos buracos (o buffer esvaziou no meio da fala) e quanto tempo de silêncio,
com e sem pré-buffer. Com --tocar, toca de verdade pelo Alto do coach e conta os buracos medidos no callback.

Uso: .venv\\Scripts\\python.exe scripts\\medir_picote.py [--tocar] [--vezes N]
Não mostra chave. Usa o plano grátis do Gemini (custa tokens do limite por minuto, não dinheiro).
"""
import asyncio
import os
import sys
import time
import wave
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
os.environ.setdefault("COACH_LIVE_LOG", str(AQUI / "trabalho" / "coach_lol" / "teste_picote_log.json"))
import coach_live  # noqa: E402
from google import genai  # noqa: E402
from google.genai import types  # noqa: E402

PEDIDO = ("Rita, fale em voz alta, em português do Brasil, de uma vez só, umas cinco frases seguidas explicando para o "
          "Bruno como jogar de Veigar no bot contra Jax e Sylas: farm com Q, quando usar a jaula, quando guardar a ult "
          "e como escalar para o late. Fale sem pausas longas.")


def simular(chegadas, sr, pre_s):
    """chegadas: [(t, segundos de áudio)]. Começa a tocar quando há pre_s acumulado (ou no fim do turno).
    Devolve (buracos, segundos de silêncio no meio da fala)."""
    if not chegadas:
        return 0, 0.0
    buracos, mudo = 0, 0.0
    acumulado, i = 0.0, 0
    t_inicio = None
    # espera pré-buffer
    while i < len(chegadas):
        acumulado += chegadas[i][1]
        if acumulado >= pre_s or i == len(chegadas) - 1:
            t_inicio = chegadas[i][0]
            i += 1
            break
        i += 1
    fim_tocando = t_inicio + acumulado      # hora em que o buffer acaba se nada mais chegar
    for t, dur in chegadas[i:]:
        if t > fim_tocando:                  # chegou depois de o buffer esvaziar: buraco audível
            buracos += 1
            mudo += t - fim_tocando
            fim_tocando = t
        fim_tocando += dur
    return buracos, mudo


async def uma_vez(client, tocar, n):
    cfg = types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        output_audio_transcription=types.AudioTranscriptionConfig(),
        speech_config=types.SpeechConfig(language_code="pt-BR", voice_config=types.VoiceConfig(
            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=coach_live.VOZ))),
        # 10/12: com --real usa o prompt e as ferramentas do coach (como na partida); sem, um prompt curto
        system_instruction=(coach_live.prompt_enxuto() if REAL else
                            "Você é a Rita, coach de LoL. Fale natural, em português do Brasil."),
        tools=coach_live.FERRAMENTAS_PAPO if REAL else None,
    )
    alto = coach_live.Alto() if tocar else None
    chegadas, texto, pcm = [], "", bytearray()
    async with client.aio.live.connect(model=coach_live.MODELOS[0], config=cfg) as sessao:
        await sessao.send_client_content(turns=types.Content(role="user", parts=[types.Part(text=PEDIDO)]),
                                         turn_complete=True)
        t0 = time.perf_counter()
        async with asyncio.timeout(60):
            acabou = False
            while not acabou:   # receive() termina a cada turno (ex.: depois da ferramenta)
                async for msg in sessao.receive():
                    if msg.tool_call:   # 10/12: no --real ela pode chamar ferramenta (lembrar etc.): responde vazio
                        print("ferramenta:", [f.name for f in msg.tool_call.function_calls])
                        await sessao.send_tool_response(function_responses=[types.FunctionResponse(
                            id=f.id, name=f.name, response={"resultado": "nada a acrescentar"})
                            for f in msg.tool_call.function_calls])
                        continue
                    sc = msg.server_content
                    if not sc:
                        continue
                    if sc.output_transcription and sc.output_transcription.text:
                        texto += sc.output_transcription.text
                    for p in (sc.model_turn.parts if sc.model_turn else []) or []:
                        if p.inline_data and p.inline_data.data:
                            d = p.inline_data.data
                            chegadas.append((time.perf_counter() - t0, len(d) / 2 / coach_live.SR_VOZ))
                            pcm.extend(d)
                            if alto:
                                alto.tocar(d)
                    if sc.turn_complete and chegadas:
                        acabou = True; break
    if alto:
        while alto.falando:
            await asyncio.sleep(0.1)
        await asyncio.sleep(0.5)
    total = sum(d for _, d in chegadas)
    dur_ger = chegadas[-1][0] - chegadas[0][0] if chegadas else 0
    tam = sorted(d for _, d in chegadas)
    intervalos = sorted(b[0] - a[0] for a, b in zip(chegadas, chegadas[1:]))
    print(f"\n=== rodada {n}: {len(chegadas)} pedaços, {total:.1f} s de voz gerados em {dur_ger:.1f} s "
          f"(velocidade {total / dur_ger if dur_ger else 0:.2f}x tempo real)")
    if tam:
        print(f"pedaço: mediana {tam[len(tam)//2]*1000:.0f} ms; 1.º áudio em {chegadas[0][0]:.2f} s")
    if intervalos:
        print(f"intervalo entre pedaços: mediana {intervalos[len(intervalos)//2]*1000:.0f} ms, "
              f"maior {intervalos[-1]*1000:.0f} ms")
    for pre in (0.0, 0.2, 0.4, 0.6, 1.0):
        b, m = simular(chegadas, coach_live.SR_VOZ, pre)
        print(f"pré-buffer {pre:.1f} s → {b} buracos, {m:.2f} s de silêncio no meio da fala")
    # 10/12: o portão do coach. Antigo: cada pedaço só sai com 0,6 s sem voz do Bruno no mic. Novo: depois de
    # começar, sai direto. Cena: o Bruno fala por 2 s logo depois que ela começa ("É assim que se fala, Ritinha").
    if chegadas:
        t_fim = chegadas[-1][0] + 0.05          # turn_complete: o resto é solto de uma vez
        ini_b = chegadas[0][0] + 0.8
        fim_b = ini_b + 2.0
        for nome, antigo in (("ANTIGO (pausa se ele fala)", True), ("NOVO (sai direto)", False)):
            soltos, pend = [], 0.0
            for t, d in chegadas:
                pend += d
                bruno = ini_b <= t < fim_b + 0.6
                if not (antigo and bruno and soltos):
                    soltos.append((t, pend)); pend = 0.0
            if pend:
                soltos.append((t_fim, pend))   # no turn_complete o coach solta tudo
            b, m = simular(soltos, coach_live.SR_VOZ, 0.0)
            print(f"Bruno falando 2 s no meio → portão {nome}: {b} buraco(s), {m:.2f} s de silêncio no meio da fala")
    if alto:
        print(f"Alto real: {getattr(alto, 'engasgos', 0)} engasgos da placa; "
              f"{getattr(alto, 'buracos', 'n/d')} buracos de buffer (contador novo)")
    saida = AQUI / "trabalho" / "coach_lol" / f"teste_picote_{n}.wav"
    with wave.open(str(saida), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(coach_live.SR_VOZ); w.writeframes(bytes(pcm))
    print(f"texto: {texto.strip()[:160]}")
    print(f"áudio gerado (sem picote da rede): {saida}")


REAL = "--real" in sys.argv


async def main():
    tocar = "--tocar" in sys.argv
    vezes = int(sys.argv[sys.argv.index("--vezes") + 1]) if "--vezes" in sys.argv else 1
    client = genai.Client(api_key=coach_live.GEMINI_KEY, http_options={"api_version": "v1beta"})
    for n in range(1, vezes + 1):
        await uma_vez(client, tocar, n)


if __name__ == "__main__":
    asyncio.run(main())
