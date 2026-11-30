"""Decisões sobre as críticas do Gemini/Codex (30/11), gravadas em trabalho/estudio/<video>/tratamento.json.
O Bruno pediu para PRESERVAR os arquivos da produção de 30/11: nenhum MASTER é re-renderizado aqui.
Críticas plausíveis ficam "adiado" (proposta para o Bruno na prévia); as que contrariam o vídeo real ficam "rejeitado"."""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
EST = RAIZ / "trabalho" / "estudio"
PRESERVAR = "Bruno pediu em 30/11 para preservar os arquivos desta produção; proposta vai para a prévia e só entra se ele quiser."
FALA = ("Rejeitado: 14–22 s do Short é o trecho 864,3–872,4 da gravação, com as falas reais do Bruno "
        "'Que isso, hein, Bruno?' e 'É o que o Gomes diria.' Regra: fala que entra vai inteira (o Gemini não ouviu a fala).")
FORA = "Rejeitado: tempo fora do vídeo ou trecho errado. O longo tem 324 s; o Gemini citou 396/420/511 s e pôs a luta do dragão em 5:01, mas ela é em 3:00–4:11 (roteiro.json). A marcação não confere com o MASTER."

DECISOES = {
    "short_veigar_double_dragao": [
        ("rejeitado", FALA), ("rejeitado", FALA), ("rejeitado", FALA),
        ("rejeitado", "Bruno decidiu 'Manter' (30/11, decisão 3): o gancho repete a promessa do título do Short "
                      "e o double chega aos 9 s de 22 s."),
    ],
    # v2 (30/11, depois do "Pode cortar" do Bruno): a revisão da v1 pediu o corte do recall 6–14 s -> APLICADO
    # (pedaços 959–966,9 + 973,2–1011,9). Estas são as críticas da revisão da v2 (46,6 s).
    "short_veigar_rendicao": [
        ("rejeitado", "Bruno decidiu 'Manter' (30/11, decisão 2): chips são dados reais da Riot e fazem parte do estilo aprovado."),
        ("rejeitado", "A timeline oficial da Riot (match-v5) registra TOP_LANE OUTER_TURRET aos 904,0 s = 960,9 s na tela: "
                      "a legenda 'TORRE DO TOP DERRUBADA' está correta."),
        ("rejeitado", "Bruno decidiu 'Manter' (30/11, decisão 2): chip da assistência fica."),
        ("rejeitado", "0–4 s não é estático: luta com a torre do top caindo aos 1,9 s (quadros conferidos)."),
        ("rejeitado", "Bruno decidiu 'Manter' (30/11, decisão 2): a rendição é a promessa do título do Short; reordenar "
                      "quebraria a cronologia e o fim no banner VITÓRIA."),
        ("rejeitado", "Bruno decidiu 'Manter' (30/11, decisão 2): chips de torre e assistência ficam."),
    ],
    # v2 (30/11): decisão 4 do Bruno APLICADA (lapso da saída da base 10,8 s -> 4,0 s, 13,5x). Críticas da revisão da v2:
    "longo_veigar_mid_double_dragao": [
        ("rejeitado", "Bruno decidiu (30/11) parar de encurtar o longo: ele conta a partida inteira e está em 5:17 (mínimo 5 min). "
                   "O longo tem 5:17, perto do mínimo de 5 min, e os lapsos já estão só no silêncio."),
        ("rejeitado", "Webcam fixa no canto é o formato aprovado (rosto do Bruno, fundo desfocado); não cobre lance."),
        ("rejeitado", "Cartão de runas com entrada seca marca a passagem da prévia para os dados (o próprio Codex discorda)."),
        ("rejeitado", "32–39 s: Bruno decidiu parar de encurtar o longo (30/11)."),
        ("rejeitado", "59–104 s: a maior parte já é lapso; Bruno decidiu parar de encurtar o longo (30/11)."),
        ("rejeitado", "229–236 s: Bruno decidiu parar de encurtar o longo (30/11)."),
        ("rejeitado", "349–356 s está fora do vídeo (o longo v2 tem 316,9 s): marcação errada do Gemini."),
        ("rejeitado", "0:59–1:44: Bruno decidiu parar de encurtar o longo (30/11)."),
        ("rejeitado", "Gancho que entrega o double: o Bruno manteve o mesmo padrão nos dois Shorts (decisões 2 e 3); "
                      "o título do longo também promete o double/rendição."),
        ("rejeitado", "0:32–0:39: Bruno decidiu parar de encurtar o longo (30/11)."),
    ],
}

for nome, decs in DECISOES.items():
    f = EST / nome / "tratamento.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    assert len(d["itens"]) == len(decs), (nome, len(d["itens"]), len(decs))
    for it, (dec, mot) in zip(d["itens"], decs):
        it["decisao"], it["motivo"] = dec, mot
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(nome, [x[0] for x in decs])
