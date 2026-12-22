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
    # v2 (30/11): decisão 4 do Bruno APLICADA (lapso da saída da base 10,8 s -> 4,0 s, 13,5x).
    # v3 (30/11): v2 + música da Biblioteca de Áudio só nos 6 time-lapses. Críticas da revisão da v3:
    "longo_veigar_mid_double_dragao": [
        ("rejeitado", "Reduzir caminhada/compras: Bruno decidiu parar de encurtar o longo (30/11)."),
        ("rejeitado", "Queda aos 59 s é a transição planejada jogo -> música do time-lapse (pedido do Bruno: lapso com "
                      "música de fundo). Medido: música nos lapsos -12,6 e -11,7 LUFS integrados x jogo a 100% -13,8 e "
                      "-14,9; a queda de curto prazo dura ~1 s depois do whoosh. Não há fala do Bruno perto de 0:59."),
        ("rejeitado", "341 s está fora do vídeo (o longo v3 tem 316,9 s); a legenda 'Que isso, hein, Bruno?' entra "
                      "no início exato da fala na transcrição (13,3 s)."),
        ("rejeitado", "32–42 s: Bruno decidiu parar de encurtar o longo (30/11)."),
        ("rejeitado", "58–102 s: a maior parte já é time-lapse com música; Bruno decidiu parar de encurtar o longo (30/11)."),
        ("rejeitado", "226–236 s: Bruno decidiu parar de encurtar o longo (30/11)."),
        ("rejeitado", "0:58–1:42: Bruno decidiu parar de encurtar o longo (30/11). Não há fala do Bruno perto de 0:59; a variação de volume é a entrada da música."),
        ("rejeitado", "0:32–0:42: Bruno decidiu parar de encurtar o longo (30/11)."),
        ("rejeitado", "5:41 está fora do vídeo (316,9 s); a legenda 'Que isso' já está sincronizada com a transcrição."),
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
