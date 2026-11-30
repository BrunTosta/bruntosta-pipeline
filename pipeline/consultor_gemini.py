"""Consultor experimental: compra é bloqueada até validação estruturada completa."""
import os
import re

MODELO = os.environ.get("RITA_CONSULTOR_GEMINI_MODELO", "gemini-3.8-flash")
COMPRA = re.compile(r"\b(item|itens|build|compr\w*|fech\w*|ouro|gold|botas?|component\w*)\b", re.I)


def consultar(pergunta, retrato, chave, cliente=None):
    if not retrato or "Fora de partida" in retrato:
        return "Sem dados atuais da partida, não consigo dar um conselho específico."
    if COMPRA.search(pergunta):
        return "A recomendação de compra está em teste; não posso confirmar item ou preço com segurança."
    if not chave:
        return "O consultor Gemini não está configurado."
    if cliente is None:
        from google import genai
        cliente = genai.Client(api_key=chave)
    instrucao = ("Você é consultor de League of Legends. Use exclusivamente os dados fornecidos. "
                 "Não invente acontecimentos, itens, habilidades ou posições. Não recomende compras. "
                 "Se faltarem dados, diga isso. Responda em até duas frases em português brasileiro.\n"
                 f"DADOS: {retrato}\nPERGUNTA: {pergunta}")
    try:
        r = cliente.models.generate_content(model=MODELO, contents=instrucao)
        return (r.text or "Não consegui formular uma resposta confiável.").strip()
    except Exception:
        return "O consultor Gemini não respondeu; não vou inventar uma orientação."
