"""Capa pintada do longo Veigar 30/11 no estilo aprovado em 26/11 ("CARREGANDO"), gerada pelo Codex (decisão 6, Bruno: "Gerar 2 opções").
Referências: capa aprovada (estilo), fotos do rosto do Bruno, arte semi-realista do Veigar e um quadro real do double kill.
Saída: imagens/capa_veigar_2026-11-30/opcao_A.png e opcao_B.png. Nada vai para o lote sem o Bruno escolher.
Uso: .venv\\Scripts\\python.exe -X utf8 trabalho\\producao_2026-11-30\\capa_codex.py [A|B]"""
import sys
from pathlib import Path

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import agentes  # noqa: E402

REFS = [RAIZ / "imagens/capa_veigar_2026-11-26/capa_v1.png",
        RAIZ / "assets/rosto/ref_frente_1.jpg", RAIZ / "assets/rosto/ref_frente_2.jpg",
        RAIZ / "imagens/capa_veigar_2026-11-26/veigar_realista_v1.png",
        AQUI / "_capa_quadro.png"]
DEST = RAIZ / "imagens" / "capa_veigar_2026-11-30"

BASE = (
    "Miniatura de YouTube 16:9 (1280x720 ou maior), pintura digital semi-realista de cinema, exatamente no estilo da "
    "primeira imagem anexada (capa aprovada 'CARREGANDO'): cores saturadas, roxo e verde mágico, luz dramática, neve "
    "e clima de inverno do mapa. O homem em primeiro plano é o criador do canal: use as fotos anexadas 2 e 3 para o "
    "rosto ficar parecido (cabelo cacheado escuro, barba curta, fone de ouvido preto). Rosto GRANDE, ocupando cerca de "
    "um terço da imagem, expressão forte e legível em tamanho de celular. O Veigar segue a arte anexada 4: pequeno "
    "mago de chapéu roxo enorme com detalhes de metal, rosto TODO na sombra do chapéu, só os dois olhos amarelos "
    "brilhando, cajado com orbe roxo. Exatamente UMA palavra em letras amarelas grossas com contorno preto, no canto "
    "superior esquerdo, sem nenhum outro texto, logo ou marca. Não copie a composição da capa de referência; só o estilo. ")
OPCOES = {
    "A": BASE + (
        "IDEIA: o time inimigo se RENDEU aos 15 minutos. Ao fundo, a jaula verde de pedras-cristal do Veigar (como no quadro "
        "anexado 5) prende vários campeões inimigos genéricos de armadura, que agitam pequenas BANDEIRAS BRANCAS de rendição. "
        "O Veigar flutua acima da jaula com o cajado erguido. Em primeiro plano à direita, o criador ri sem acreditar, "
        "mão na cabeça. Palavra amarela: RENDERAM"),
    "B": BASE + (
        "IDEIA: o double kill na luta do Dragão da Montanha. Ao fundo, um dragão de pedra e terra (Dragão da Montanha) e uma "
        "explosão roxa enorme do Veigar atingindo dois inimigos genéricos que caem (uma maga de cabelo branco com esferas "
        "escuras e um guerreiro grande com cabeça de chacal), sem rostos detalhados de personagens oficiais. O Veigar no "
        "centro com o cajado erguido. Em primeiro plano à direita, o criador de boca aberta, olhos arregalados, punho "
        "fechado comemorando. Palavra amarela: DOUBLE"),
}


# A2 (30/11, Bruno escolheu A e pediu: "dentro da gaiola tivessem a persona dos reais campeões inimigos dessa partida").
# Inimigos pela API oficial (EUW1_8061310579): Aatrox top, Nasus selva, Syndra mid, Caitlyn bot, Pyke suporte.
INIMIGOS = ["Aatrox", "Nasus", "Syndra", "Caitlyn", "Pyke"]
REFS_A2 = ([DEST / "opcao_A.png", RAIZ / "assets/rosto/ref_frente_1.jpg", RAIZ / "assets/rosto/ref_frente_2.jpg"]
           + [DEST / "refs_inimigos" / f"{c}.jpg" for c in INIMIGOS])
OPCOES["A2"] = (
    "Refaça a PRIMEIRA imagem anexada (miniatura aprovada) mantendo TUDO igual: mesma composição, mesmo estilo de pintura "
    "digital semi-realista, mesma palavra amarela 'RENDERAM' no canto superior esquerdo, mesmo Veigar flutuando acima "
    "com o cajado (rosto na sombra do chapéu, só olhos amarelos), mesmo homem em primeiro plano à direita com a mão na "
    "cabeça (use as fotos 2 e 3 para o rosto), mesma neve e mesma jaula verde de cristal. A ÚNICA mudança: dentro da "
    "jaula, troque os soldados genéricos pelos CINCO campeões inimigos reais desta partida, reconhecíveis pelas artes "
    "oficiais anexadas (imagens 4 a 8): Aatrox (guerreiro demoníaco alado com espada enorme), Nasus (guardião com "
    "cabeça de chacal), Syndra (maga de cabelo branco com esferas escuras), Caitlyn (xerife de chapéu com rifle "
    "longo) e Pyke (assassino afogado com arpão). Os cinco presos, derrotados e agitando BANDEIRAS BRANCAS de rendição, "
    "com rostos e silhuetas legíveis em tamanho de celular. Nenhum outro texto além de 'RENDERAM'.")

if __name__ == "__main__":
    for k in (sys.argv[1:] or ["A", "B"]):
        refs = REFS_A2 if k == "A2" else REFS
        p = agentes.codex_imagem(OPCOES[k], DEST / f"opcao_{k}.png", referencias=refs, timeout=900, tarefa=f"capa-veigar-30-11-{k}")
        print(k, p)
