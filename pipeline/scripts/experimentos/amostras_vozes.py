"""amostras_vozes.py — gera e toca amostras de vozes do Gemini Live para escolher as vozes do Rito e do Gomes (16/11).

Uso: .venv\\Scripts\\python.exe scripts\\amostras_vozes.py
Salva em trabalho\\vozes_teste\\<personagem>_<voz>.wav e toca cada uma em seguida.
"""
import asyncio, sys, time, wave
from pathlib import Path

import numpy as np
import sounddevice as sd

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
import coach_live as cl  # noqa: E402
from google import genai  # noqa: E402
from google.genai import types  # noqa: E402

SAIDA = AQUI / "trabalho" / "vozes_teste"
AMOSTRAS = [
    # Rito com voz feminina: pé no chão, firme
    ("rito", "Kore", "firme", "Fala, Veigar. Essa troca foi ruim, hein? Entrou sem flash e sem wave. Bora jogar mais safe agora."),
    ("rito", "Sulafat", "quente", "Fala, Veigar. Essa troca foi ruim, hein? Entrou sem flash e sem wave. Bora jogar mais safe agora."),
    ("rito", "Gacrux", "madura", "Fala, Veigar. Essa troca foi ruim, hein? Entrou sem flash e sem wave. Bora jogar mais safe agora."),
    # Gomes com voz mais encorpada: empolgado
    ("gomes", "Algenib", "rouca e grave", "O NOSSO VEIGAR TÁ IMPOSSÍVEL NO BOT! Rito, você viu essa? Ninguém segura esse baixinho!"),
    ("gomes", "Orus", "firme e grave", "O NOSSO VEIGAR TÁ IMPOSSÍVEL NO BOT! Rito, você viu essa? Ninguém segura esse baixinho!"),
    ("gomes", "Charon", "grave e clara", "O NOSSO VEIGAR TÁ IMPOSSÍVEL NO BOT! Rito, você viu essa? Ninguém segura esse baixinho!"),
    ("gomes", "Fenrir", "a atual", "O NOSSO VEIGAR TÁ IMPOSSÍVEL NO BOT! Rito, você viu essa? Ninguém segura esse baixinho!"),
]


async def gerar(cliente, voz, frase):
    cfg = types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        system_instruction="Você é um dublador brasileiro. Fale EXATAMENTE a frase pedida, em português do Brasil, "
                           "com naturalidade e a emoção que ela pede. Não acrescente nada.",
        speech_config=types.SpeechConfig(language_code="pt-BR", voice_config=types.VoiceConfig(
            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voz))))
    async with cliente.aio.live.connect(model=cl.MODELOS[0], config=cfg) as s:
        await s.send_client_content(turns=types.Content(role="user", parts=[types.Part(text=f"Fale: {frase}")]),
                                    turn_complete=True)
        audio = b""
        async for msg in s.receive():
            sc = msg.server_content
            if sc and sc.model_turn:
                for p in sc.model_turn.parts or []:
                    if p.inline_data and p.inline_data.data:
                        audio += p.inline_data.data
            if sc and sc.turn_complete:
                break
    return audio


async def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    cliente = genai.Client(api_key=cl.GEMINI_KEY, http_options={"api_version": "v1beta"})
    for quem, voz, jeito, frase in AMOSTRAS:
        try:
            audio = await gerar(cliente, voz, frase)
        except Exception as e:
            print(f"⚠️ {voz}: {str(e)[:100]}", flush=True)
            continue
        arq = SAIDA / f"{quem}_{voz}.wav"
        with wave.open(str(arq), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(cl.SR_VOZ); w.writeframes(audio)
        print(f"▶ {quem.upper()} — voz {voz} ({jeito}): {arq.name}", flush=True)
        sd.play(np.frombuffer(audio, dtype=np.int16), cl.SR_VOZ)
        sd.wait()
        time.sleep(0.8)


if __name__ == "__main__":
    asyncio.run(main())
