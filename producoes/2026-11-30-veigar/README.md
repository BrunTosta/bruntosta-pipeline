# Veigar mid · 30/11/2026

- **Data:** gravação de 30/11/2026, 01:49 (Lisboa). Horários de publicação em Lisboa.
- **Resumo:** ranqueada solo/duo, Veigar mid, vitória aos 15:50 porque o time inimigo se rendeu, 22 a 10. KDA 6/4/3, double kill (Syndra e Nasus) na luta do Dragão da Montanha, 9.158 de dano (6º da partida). O Bruno quase não falou (3 falas) e a Rita não estava ligada.
- **Fontes:** histórico oficial pelo cliente do LoL (`riot_lcu.py`, partida EUW1_8061310579), com os tempos na tela medidos pelo HUD. Os dados brutos da Riot ficam fora do Git, porque trazem os nicks dos outros jogadores.
- [Textos de publicação](textos.md) · [lote preparado](lote_veigar_2026-11-30.json) (`"aprovado": false`) · [manifesto do checklist](manifesto_producao.json) · [scripts desta produção](scripts/)

| Entrega | Plataforma | Arquivo | Horário proposto (Lisboa) | Status | Link publicado |
|---|---|---|---|---|---|
| Longo (5:24) | YouTube | `longo_veigar_mid_double_dragao.mp4` | 01/12/2026, 22h | Revisado; aguarda aprovação | — |
| Double kill (22 s) | YouTube Shorts | `short_veigar_double_dragao.mp4` | 06/12/2026, 21h | Revisado; aguarda aprovação | — |
| Rendição (53 s) | YouTube Shorts | `short_veigar_rendicao.mp4` | 07/12/2026, 21h | Revisado; aguarda aprovação | — |
| Double kill | TikTok | `short_veigar_double_dragao.mp4` | 06/12/2026, 20h | Revisado; aguarda aprovação | — |
| Rendição | TikTok | `short_veigar_rendicao.mp4` | 07/12/2026, 20h | Revisado; aguarda aprovação | — |

## Onde estão os arquivos (fora do Git)

| O quê | Local |
|---|---|
| Gravação bruta (`2026-11-30 01-49-46.mp4`, 1,8 GB) | `C:\Users\brunn\Videos\bruntosta-pipeline\entrada\` |
| Masters (1080p60 e 1080x1920, ~20 Mbps), capa provisória e `previa.html` | `C:\...\bruntosta-pipeline\saida\producao_2026-11-30\` |
| Arquivos e legendas do TikTok | `C:\...\bruntosta-pipeline\saida\tiktok\2026-11-30_veigar\` |
| Transcrição, `kda.json`, dados da Riot | `C:\...\bruntosta-pipeline\trabalho\2026-11-30_01-49-46\` |
| Cópias de revisão e quadros conferidos | `C:\...\bruntosta-pipeline\trabalho\estudio\<vídeo>\` |
| Backup externo | **ainda não feito**: rodar `Backup para HD externo.bat` com um HD conectado. Não há cópia desta produção no D: nem no Drive. |

Os sha256 dos masters estão no lote. Use-os para conferir qualquer cópia.

## Revisão (30/11)

- **Checagem técnica local:** os 3 masters passaram (−14,8 / −14,4 / −14,3 LUFS; true peak < −1 dBTP; quadros conferidos).
- **Gemini e Codex:** revisão completa nos 3 masters. Gemini deu nota 8 aos três; o Codex, 7 aos três. Pareceres e decisões em [revisao/](revisao/).
- **Decisões:** são 17 críticas.
  - **Recusadas (7):** as que contrariam o vídeo, com tempos fora do longo ou corte em cima de fala do Bruno.
  - **Adiadas (10):** as plausíveis. O Bruno pediu para preservar os arquivos desta produção, então nenhum master foi refeito. Elas aparecem na prévia para ele decidir: enxugar o recall de 6–14 s no Short da rendição, cortes secos nos lapsos do longo e duas trocas de gancho.
- **Checklist:** `producao.py checar veigar_2026-11-30` = CONCLUÍDA.

## Antes de publicar

- [x] Reconectar Gemini e Codex e concluir a revisão.
- [ ] Decidir as 10 propostas adiadas da revisão (prévia).
- [ ] Capa definitiva. Hoje é a provisória (foto + quadro real). O Codex voltou e o estilo aprovado foi recuperado (`imagens/capa_veigar_2026-11-26/capa_v1.png`), então dá para gerar a capa pintada se o Bruno quiser.
- [ ] Trilha licenciada: estes cortes não têm música. A Biblioteca de Áudio precisa ser baixada de novo.
- [ ] Validar a agenda real do canal (falta o token do YouTube) e os horários.
- [ ] Conferir capítulos, créditos e textos finais na prévia.
- [ ] Registrar o "aprovado" do Bruno e, depois de publicar, salvar os links por plataforma.
- [ ] Depois que o longo estiver público: ligar os dois Shorts a ele como "Vídeo relacionado" no YouTube Studio.

**Aprovação:** pendente. Nada foi publicado nem agendado.

## Passagem

- **Mudanças de 30/11 (tarde):** revisão Gemini/Codex, decisões gravadas (`scripts/tratar_criticas.py`), prévia regenerada com a revisão, ficha completada.
- **Verificações:** checklist CONCLUÍDA; 62/62 testes; integrações conforme o [guia de restauração](../../docs/restauracao.md).
- **Próxima ação:**
  - **Bruno:** ver a prévia, decidir as propostas e aprovar (ou pedir mudanças).
  - **Bruno:** refazer o token do YouTube.
  - **Claude ou Codex:** depois do "aprovado", publicar pelo lote.
