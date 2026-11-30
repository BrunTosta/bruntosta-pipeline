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
        ("adiado", "Troca de texto do gancho ('DOUBLE KILL DE VEIGAR NA LUTA DO DRAGÃO' por 'Veigar chegou pra luta do dragão'): "
                   "opção editorial válida, sem erro de fato. " + PRESERVAR),
    ],
    "short_veigar_rendicao": [
        ("adiado", "Enxugar o recall/farm de 6–14 s é plausível (sem fala nesse trecho). " + PRESERVAR),
        ("adiado", "Mesmo trecho 6–14 s. " + PRESERVAR),
        ("adiado", "Mesmo trecho 6–14 s. " + PRESERVAR),
        ("adiado", "Trocar o gancho por 'Renderam aos 15:50' (tempo exato, confere com a Riot). " + PRESERVAR),
        ("rejeitado", "Não há reação do Bruno na webcam no fim desta partida (ele quase não falou; transcrição só tem 3 falas, todas antes)."),
    ],
    "longo_veigar_mid_double_dragao": [
        ("adiado", "Diretriz geral (encurtar lapsos). Os lapsos já estão a 500% e só no silêncio (regra de ritmo). " + PRESERVAR),
        ("adiado", "39–49 s é lapso de 500% saindo da base, sem fala. Corte seco é opção. " + PRESERVAR),
        ("adiado", "97–109 s é lapso de 500% no mid, sem fala. " + PRESERVAR),
        ("rejeitado", FORA),
        ("rejeitado", FORA),
        ("rejeitado", FORA),
        ("adiado", "1:45–2:00 é trecho a 100% depois de lapso; sem fala do Bruno. " + PRESERVAR),
        ("adiado", "Mesmo trecho 39–49 s. " + PRESERVAR),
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
