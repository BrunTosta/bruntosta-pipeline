"""vozes_rita_gomes.py — grava falas da Rita (voz Kore) e do Gomes (voz Orus) com o Gemini Live, para vídeos (16/11).

Uso: .venv\\Scripts\\python.exe scripts\\vozes_rita_gomes.py <roteiro.json> <pasta_saida>
roteiro.json: [{"quem": "gomes"|"rita", "texto": "...", "jeito": "empolgado"}, ...]
Gera <pasta>/NN_quem.wav (24 kHz mono) + falas.json com a duração de cada fala.
"""
import asyncio, json, sys, wave
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))
import coach_live as cl  # noqa: E402
from google import genai  # noqa: E402
from google.genai import types  # noqa: E402

VOZES = {"rita": "Kore", "gomes": "Orus"}
JEITO = {"rita": "firme, segura, com um sorriso no canto da boca, pé no chão",
         "gomes": "empolgado, energia de narrador de e-sports, sorrindo"}


async def gravar(cliente, quem, texto, jeito):
    cfg = types.LiveConnectConfig(
        response_modalities=["AUDIO"],
        system_instruction=("Você é dublador(a) brasileiro(a) de um canal de League of Legends. Fale EXATAMENTE a frase "
                            "pedida, palavra por palavra, em português do Brasil, natural e com o tom indicado. Não "
                            "acrescente nem tire nada, não leia o tom em voz alta."),
        speech_config=types.SpeechConfig(language_code="pt-BR", voice_config=types.VoiceConfig(
            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=VOZES[quem]))),
        output_audio_transcription=types.AudioTranscriptionConfig())
    async with cliente.aio.live.connect(model=cl.MODELOS[0], config=cfg) as s:
        await s.send_client_content(turns=types.Content(role="user", parts=[types.Part(
            text=f"Tom: {jeito or JEITO[quem]}. Frase: {texto}")]), turn_complete=True)
        audio, dito = b"", ""
        async for msg in s.receive():
            sc = msg.server_content
            if sc and sc.model_turn:
                for p in sc.model_turn.parts or []:
                    if p.inline_data and p.inline_data.data:
                        audio += p.inline_data.data
            if sc and sc.output_transcription and sc.output_transcription.text:
                dito += sc.output_transcription.text
            if sc and sc.turn_complete:
                break
    return audio, dito.strip()


async def main(roteiro, pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    cliente = genai.Client(api_key=cl.GEMINI_KEY, http_options={"api_version": "v1beta"})
    saida = []
    for i, fala in enumerate(roteiro):
        audio, dito = await gravar(cliente, fala["quem"], fala["texto"], fala.get("jeito"))
        arq = pasta / f"{i:02d}_{fala['quem']}.wav"
        with wave.open(str(arq), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(cl.SR_VOZ); w.writeframes(audio)
        dur = len(audio) / 2 / cl.SR_VOZ
        saida.append({**fala, "arquivo": arq.name, "dur": round(dur, 3), "dito": dito})
        print(f"{arq.name}: {dur:.2f}s | pedido: {fala['texto']} | dito: {dito}", flush=True)
    (pasta / "falas.json").write_text(json.dumps(saida, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), Path(sys.argv[2])))
