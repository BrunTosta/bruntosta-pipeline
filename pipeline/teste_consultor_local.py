"""Avaliação isolada do consultor local; não se conecta ao coach nem altera a live."""
import argparse
import json
import time
import urllib.request

MODELO = "llama3.2:3b"
CASOS = [
    ("Veigar tem 600 de ouro e o custo restante do item é 1250.", False),
    ("Veigar tem 1250 de ouro e o custo restante do item é 1250.", True),
    ("Miss Fortune tem 1800 de ouro e o custo restante do item é 1200.", True),
    ("Miss Fortune tem 0 de ouro e o custo restante do item é 300.", False),
]


def pode_comprar(ouro, custo_restante):
    if ouro is None or custo_restante is None or ouro < 0 or custo_restante < 0:
        return None
    return ouro >= custo_restante


def resposta_segura(ouro, custo_restante):
    pode = pode_comprar(ouro, custo_restante)
    if pode is None:
        return "Não consigo confirmar a compra: faltam dados confiáveis."
    if pode:
        return "Sim, o ouro informado cobre o custo restante."
    return f"Não, faltam {custo_restante - ouro} de ouro para fechar o item."


def compra_de_componentes(total, componentes_necessarios, componentes_possuidos, precos, ouro):
    """Calcula somente com dados completos; não estima receitas nem compra de itens."""
    from collections import Counter
    if total is None or ouro is None or total < 0 or ouro < 0:
        return None
    necessarios, possuidos = Counter(componentes_necessarios), Counter(componentes_possuidos)
    if any(c not in precos or precos[c] is None or precos[c] < 0 for c in necessarios):
        return None
    desconto = sum(min(qtd, possuidos[c]) * precos[c] for c, qtd in necessarios.items())
    if desconto > total:
        return None
    custo = total - desconto
    return {"custo_restante": custo, "pode_comprar": ouro >= custo, "falta_ouro": max(0, custo - ouro)}


def consultar(texto):
    corpo = json.dumps({"model": MODELO, "stream": False,
                        "prompt": "Você é consultor de League of Legends. Build significa itens do campeão. "
                                  "Use somente os dados dados e responda em uma frase curta. " + texto,
                        "options": {"temperature": 0, "num_predict": 80}}).encode()
    req = urllib.request.Request("http://127.0.0.1:11434/api/generate", data=corpo,
                                 headers={"Content-Type": "application/json"})
    inicio = time.monotonic()
    with urllib.request.urlopen(req, timeout=45) as resposta:
        dados = json.load(resposta)
    return dados.get("response", ""), round(time.monotonic() - inicio, 2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--modelo", default=MODELO)
    MODELO = parser.parse_args().modelo
    for dados, esperado in CASOS:
        try:
            texto, segundos = consultar(dados + " Pode fechar o item agora? Responda sim ou não e explique.")
            print(json.dumps({"caso": dados, "pode_comprar": esperado, "resposta_modelo": texto,
                              "segundos": segundos}, ensure_ascii=False), flush=True)
        except Exception as erro:
            print(json.dumps({"caso": dados, "erro": type(erro).__name__}, ensure_ascii=False), flush=True)
