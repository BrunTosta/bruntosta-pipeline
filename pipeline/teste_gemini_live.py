"""Teste isolado de latência do Gemini Live com fatos fictícios, sem áudio no alto-falante."""
import asyncio
import time
import sys

import coach_live
from google import genai
from google.genai import types


async def main():
    client = genai.Client(api_key=coach_live.GEMINI_KEY, http_options={"api_version": "v1beta"})
    cfg = types.LiveConnectConfig(response_modalities=["AUDIO"],
        output_audio_transcription=types.AudioTranscriptionConfig(),
        system_instruction="Você é comentarista de LoL. Use somente os fatos fornecidos, sem inventar. Responda em uma frase curta.")
    inicio = time.monotonic()
    try:
        async with client.aio.live.connect(model=coach_live.MODELOS[0], config=cfg) as sessao:
            conectado = time.monotonic()
            pergunta = " ".join(sys.argv[1:]) or "Partida fictícia: placar 5 a 5, nenhum outro dado confirmado. O que sabemos?"
            await sessao.send_client_content(turns=types.Content(role="user", parts=[types.Part(text=pergunta)]), turn_complete=True)
            primeiro, texto = None, ""
            async with asyncio.timeout(45):
                async for msg in sessao.receive():
                    sc = msg.server_content
                    if not sc:
                        continue
                    if sc.output_transcription and sc.output_transcription.text:
                        texto += sc.output_transcription.text
                    for p in (sc.model_turn.parts if sc.model_turn else []) or []:
                        if p.inline_data and p.inline_data.data and primeiro is None:
                            primeiro = time.monotonic()
                    if sc.turn_complete:
                        break
            print(f"conexao={conectado-inicio:.2f}s primeiro_audio={primeiro-conectado if primeiro else -1:.2f}s "
                  f"total={time.monotonic()-conectado:.2f}s texto={texto}", flush=True)
    except Exception as erro:
        print(f"falha={type(erro).__name__} codigo={getattr(erro, 'code', None)}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
