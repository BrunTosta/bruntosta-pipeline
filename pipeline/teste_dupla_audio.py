"""Experimento isolado: Rita fala e Gomes recebe o áudio dela, sem transcrição como entrada."""
import asyncio
import time
import numpy as np
import sounddevice as sd
from scipy.signal import resample_poly
from google import genai
from google.genai import types
import coach_live


async def receber(sessao):
    audio, texto, primeiro = [], '', None
    async with asyncio.timeout(45):
        async for msg in sessao.receive():
            sc = msg.server_content
            if not sc:
                continue
            if sc.output_transcription and sc.output_transcription.text:
                texto += sc.output_transcription.text
            for parte in (sc.model_turn.parts if sc.model_turn else []) or []:
                if parte.inline_data and parte.inline_data.data:
                    primeiro = primeiro or time.monotonic()
                    audio.append(parte.inline_data.data)
            if sc.turn_complete:
                break
    return b''.join(audio), texto, primeiro


def config(voz, persona):
    return types.LiveConnectConfig(response_modalities=['AUDIO'],
        output_audio_transcription=types.AudioTranscriptionConfig(),
        speech_config=types.SpeechConfig(language_code='pt-BR', voice_config=types.VoiceConfig(
            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voz))),
        system_instruction=persona + ' Vocês são personagens de IA numa live, com cotidiano imaginário compartilhado. Pode brincar sobre chuva, trânsito ou café como ficção, sem alegar fatos reais sobre o Bruno. Fale em português brasileiro em uma frase curta e natural.')


async def main():
    cliente = genai.Client(api_key=coach_live.GEMINI_KEY, http_options={'api_version':'v1beta'})
    async with cliente.aio.live.connect(model=coach_live.MODELOS[0], config=config('Kore', 'Você é Rita, amiga do Bruno.')) as rita:
      async with cliente.aio.live.connect(model=coach_live.MODELOS[0], config=config('Orus', 'Você é Gomes, amigo da Rita. Ouça e responda ao áudio dela.')) as gomes:
        await rita.send_client_content(turns=types.Content(role='user', parts=[types.Part(text=
            'Converse com o Gomes de modo descontraído: conte algo imaginário e engraçado sobre chuva ou trânsito e convide ele a reagir.')]), turn_complete=True)
        audio, texto, _ = await receber(rita)
        if not audio:
            print('Rita não produziu áudio; teste interrompido.', flush=True)
            return
        print('Rita:', texto, flush=True)
        amostras = np.frombuffer(audio, dtype='<i2')
        sd.play(amostras, samplerate=24000, blocking=False)
        fim_audio = time.monotonic() + len(amostras) / 24000
        # A entrada aceita PCM mono de 16 kHz; a saída do Gemini é de 24 kHz.
        pcm = np.clip(resample_poly(amostras.astype(np.float32), 2, 3), -32768, 32767).astype('<i2').tobytes()
        inicio = time.monotonic()
        await gomes.send_client_content(turns=types.Content(role='user', parts=[
            types.Part(inline_data=types.Blob(data=pcm, mime_type='audio/pcm;rate=16000'))]), turn_complete=True)
        resposta, falado, primeiro = await receber(gomes)
        await asyncio.sleep(max(0, fim_audio - time.monotonic()))
        print('Gomes:', falado, '| espera após Rita:', round(max(0, time.monotonic()-fim_audio), 2), 's', flush=True)
        if resposta:
            for numero in range(3):
                fonte, destino = (resposta, rita) if numero % 2 == 0 else (resposta, gomes)
                amostras = np.frombuffer(fonte, dtype='<i2')
                sd.play(amostras, samplerate=24000, blocking=False)
                fim_audio = time.monotonic() + len(amostras) / 24000
                pcm = np.clip(resample_poly(amostras.astype(np.float32), 2, 3), -32768, 32767).astype('<i2').tobytes()
                await destino.send_client_content(turns=types.Content(role='user', parts=[
                    types.Part(inline_data=types.Blob(data=pcm, mime_type='audio/pcm;rate=16000'))]), turn_complete=True)
                resposta, falado, _ = await receber(destino)
                await asyncio.sleep(max(0, fim_audio - time.monotonic()))
                print(('Rita' if numero % 2 == 0 else 'Gomes') + ':', falado,
                      '| espera:', round(max(0, time.monotonic() - fim_audio), 2), 's', flush=True)
                if not resposta:
                    break
            if resposta:
                sd.play(np.frombuffer(resposta, dtype='<i2'), samplerate=24000, blocking=True)
        else:
            print('Gomes não respondeu.', flush=True)


if __name__ == '__main__':
    asyncio.run(main())
