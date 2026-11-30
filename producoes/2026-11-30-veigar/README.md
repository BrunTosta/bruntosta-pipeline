# Veigar mid · 30/11/2026

- **Data:** gravação de 30/11/2026, 01:49 (Lisboa). Horários de publicação em Lisboa.
- **Resumo:** ranqueada solo/duo, Veigar mid (rota MIDDLE confirmada pela API oficial), vitória aos 15:50 porque o time inimigo se rendeu, 22 a 10. KDA 6/4/3, double kill (Syndra e Nasus) na luta do Dragão da Montanha, 9.158 de dano (6º da partida). O Bruno quase não falou (3 falas) e a Rita não estava ligada.
- **Fontes:**
  - **Cliente do LoL:** `riot_lcu.py`, partida EUW1_8061310579.
  - **API oficial da Riot:** os 11 campos que as duas fontes têm em comum são idênticos (`comparar_riot_lcu.py`), e a timeline oficial confirma a torre do top aos 960,9 s na tela.
  - **Tempos na tela:** medidos pelo HUD.
  - Os dados brutos da Riot ficam fora do Git, porque trazem os nicks dos outros jogadores.
- [Textos de publicação](textos.md) · [lote preparado](lote_veigar_2026-11-30.json) (`"aprovado": false`) · [manifesto do checklist](manifesto_producao.json) · [scripts desta produção](scripts/)

| Entrega | Plataforma | Arquivo | Horário proposto (Lisboa) | Status | Link publicado |
|---|---|---|---|---|---|
| Longo v3 (5:17) | YouTube | `longo_veigar_mid_double_dragao.mp4` (capa `capa_longo.jpg`) | 01/12/2026, 22h | **Agendado** (privado até a hora) | https://youtu.be/cOiwMZ87MCM |
| Double kill (22 s) | YouTube Shorts | `short_veigar_double_dragao.mp4` | 06/12/2026, 21h | **Agendado** | https://youtube.com/shorts/z_RH3_KRgG8 |
| Rendição v2 (46,6 s) | YouTube Shorts | `short_veigar_rendicao.mp4` | 07/12/2026, 21h | **Agendado** | https://youtube.com/shorts/UycFwNc6FJg |
| Double kill | TikTok | `short_veigar_double_dragao.mp4` | 06/12/2026, 20h | Pronto; o Bruno arrasta no TikTok Studio | — |
| Rendição v2 | TikTok | `short_veigar_rendicao.mp4` | 07/12/2026, 20h | Pronto; o Bruno arrasta no TikTok Studio | — |

**Agenda do canal** (lida em 30/11): 6 Shorts agendados de 30/11 a 05/12, sempre às 21:00. Os horários propostos acima não batem com nenhum deles.

## Onde estão os arquivos (fora do Git)

| O quê | Local |
|---|---|
| Gravação bruta (`2026-11-30 01-49-46.mp4`, 1,8 GB) | `C:\Users\brunn\Videos\bruntosta-pipeline\entrada\` |
| Masters atuais (longo v3, rendição v2), capa definitiva `capa_longo.jpg`, capa provisória e `previa.html` | `C:\...\bruntosta-pipeline\saida\producao_2026-11-30\` |
| Versões anteriores (longo v1 e v2, rendição v1) | `C:\...\saida\producao_2026-11-30\anterior\` e `saida\tiktok\2026-11-30_veigar\anterior\` |
| Arquivos e legendas do TikTok | `C:\...\bruntosta-pipeline\saida\tiktok\2026-11-30_veigar\` |
| Transcrição, `kda.json`, dados da Riot | `C:\...\bruntosta-pipeline\trabalho\2026-11-30_01-49-46\` |
| Cópias de revisão e quadros conferidos | `C:\...\bruntosta-pipeline\trabalho\estudio\<vídeo>\` |
| Backup verificado (101 arquivos, 6,49 GB, sha256) | HD externo `E:\bruntosta-backup\producoes\veigar_2026-11-30\` (feito com a **v1** do longo e da rendição) |

O Bruno não quer usar mais o HD externo. Depois que o SSD antigo (D:) for formatado, rodar `scripts/backup_producao.py veigar_2026-11-30 --destino D:\`, que copia as versões atuais, e de preferência ter também uma cópia fora do PC. Os sha256 dos masters estão no lote.

## Revisão e decisões (30/11)

**Primeira revisão (v1):** Gemini deu 8 aos três vídeos; o Codex, 7. As 10 sugestões viraram 6 decisões, apresentadas uma de cada vez ao Bruno:

| # | Sugestão | Decisão do Bruno | Resultado |
|---|---|---|---|
| 1 | Short da rendição: cortar o farm depois do recall (8–13 s) | **Pode cortar** | Corte seco de 966,9 a 973,2 s; Short de 52,9 s para 46,6 s; revisado de novo (Gemini 7, Codex 7) |
| 2 | Short da rendição: trocar o gancho e tirar legendas | **Manter** | "ELES SE RENDERAM AOS 15 MINUTOS" e os chips ficam |
| 3 | Short do double: trocar o gancho | **Manter** | "DOUBLE KILL DE VEIGAR NA LUTA DO DRAGÃO" fica |
| 4 | Longo: lapso da saída da base (0:39–0:49) | **Encurtar para 4 s** | Lapso de 5× para 13,5× (10,8 s para 4,0 s), com o selo de velocidade correto; longo de 5:24 para 5:17; revisado de novo (Gemini 8, Codex 7) |
| 5 | Longo: mais cortes no farm e nas rotações | **Parar de encurtar** | O longo conta a partida inteira e está perto do mínimo de 5 min; as críticas de corte foram encerradas |
| 6 | Capa definitiva | **Opção A**, depois **com os inimigos reais na jaula** | Codex no estilo "CARREGANDO" (`scripts/capa_codex.py`): opção A "RENDERAM" escolhida; a pedido do Bruno virou a A2, com os 5 inimigos reais da partida (Aatrox, Nasus, Syndra, Caitlyn, Pyke, conferidos pela API oficial) agitando bandeiras brancas. `imagens/capa_veigar_2026-11-30/opcao_A2.png` → `capa_longo.jpg` (1280x720, 565 KB) |
| — | Música nos time-lapses (regra do Bruno: lapso com música de fundo, não corte seco) | **Pode colocar** | Longo v3: Like That, Getaway Powder e Drop (Biblioteca de Áudio) a 30% só nos 6 time-lapses; −14,4 LUFS, pico −1,4 dBTP; música nos lapsos −12,6/−11,7 LUFS x jogo −13,8/−14,9. Revisado de novo (9 críticas, todas recusadas com motivo) |

**Regra de ritmo do longo** (reforçada pelo Bruno em 30/11): nos momentos sem luta e sem emoção, usar time-lapse com música de fundo, não corte seco. No longo, todos os trechos acelerados são time-lapse (5× e um de 13,5×), agora com música de fundo (v3). O único corte seco foi no Short da rendição (decisão 1).

**Checklist:** `producao.py checar veigar_2026-11-30` = CONCLUÍDA, com as 3 revisões no master atual e as críticas tratadas.

## Antes de publicar

- [x] Reconectar Gemini e Codex e concluir a revisão.
- [x] Decidir as propostas da revisão (decisões 1 a 5).
- [x] Validar a agenda real do canal e os horários.
- [x] Capa definitiva: A2 (opção A com os inimigos reais).
- [x] Música nos time-lapses do longo (v3).
- [ ] Comprovante das 3 faixas usadas no YouTube Studio → Biblioteca de áudio (coluna "Atribuição"); se pedir crédito, pôr na descrição. A descrição já diz "Música dos time-lapses: Biblioteca de Áudio do YouTube".
- [ ] Conferir capítulos, créditos e textos finais na prévia. Capítulos atuais: 0:00, 0:21, 0:27, 0:39, 2:54, 4:04, 5:06.
- [x] "aprovado" do Bruno (30/11, depois de "Fica a A2") registrado no lote; agendados no YouTube e conferidos no canal (privado + publishAt certo, sem selo de IA, capa enviada); links acima.
- [ ] Depois que o longo estiver público: ligar os dois Shorts a ele como "Vídeo relacionado" no YouTube Studio.

**Aprovação:** "aprovado" do Bruno em 30/11. YouTube agendado pelo lote (`processar.py --publicar`). TikTok: o Bruno arrasta os 2 arquivos de `saida/tiktok/2026-11-30_veigar/` (legendas em `LEGENDAS.txt`, sem ligar "Conteúdo gerado por IA").

## Passagem

- **Mudanças de 30/11 (tarde e noite):**
  - restauração do YouTube e da Riot;
  - backup verificado;
  - decisões 1 a 5 aplicadas;
  - v2 do longo e da rendição renderizadas, revisadas e com checagem técnica;
  - música nos time-lapses (longo v3) e capa A2 escolhida.
- **Verificações:** checklist CONCLUÍDA; 62/62 testes; agenda lida; Riot oficial igual ao cliente do LoL.
- **Próxima ação:**
  - **Bruno:** conferir as 3 faixas no Studio (crédito na descrição se pedir) antes de 01/12 22:00; agendar os 2 TikToks; depois de 01/12 22:00, ligar os 2 Shorts ao longo como "Vídeo relacionado".
  - **Claude ou Codex:** depois do "aprovado", publicar pelo lote.
