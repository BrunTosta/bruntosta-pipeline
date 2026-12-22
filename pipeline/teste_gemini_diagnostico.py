"""Diagnóstico sem exibir credenciais nem detalhes sensíveis de erro."""
import time
import coach_live
from google import genai

cliente = genai.Client(api_key=coach_live.GEMINI_KEY)
for modelo in ("gemini-2.5-flash", "gemini-3.8-flash"):
    inicio = time.monotonic()
    try:
        r = cliente.models.generate_content(
            model=modelo,
            contents="Partida simulada de League of Legends: placar 5 a 5. "
                     "Qual é o placar? Não invente outros dados. Responda em português em uma frase.")
        print(modelo, "OK", round(time.monotonic() - inicio, 2), (r.text or "")[:400], flush=True)
    except Exception as erro:
        print(modelo, type(erro).__name__, getattr(erro, "code", None),
              getattr(erro, "status", None), flush=True)
