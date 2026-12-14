# Passagem de sessão — 14/11/2026 (Claude → próxima sessão)

Leia também: `AGENTS.md`, `PASSAGEM_CHATGPT.md` (contexto do canal e regras) e o fim de `config/diario_chatgpt.md`
(entradas marcadas "[Claude]" e "Coach"). Relatórios desta sessão (fora da pasta): `C:\Users\brunn\Videos\AUDITORIA_pipeline_2026-11-14.md`
e `C:\Users\brunn\Videos\RELATORIO_etapa1_2026-11-14.md`.

## Contexto rápido
- Teste de 30 dias com o ChatGPT em andamento (13/11 a ~13/12): as regras criativas antigas do Claude estão guardadas em
  `D:\bruntosta-backup\fora_do_teste\` e **não devem voltar** para a pasta durante o teste.
- Backup completo no HD externo: `D:\bruntosta-backup\bruntosta-pipeline\` (inclui `trabalho/` e `saida/` antigos, que não estão mais no C:).
- Forma de trabalho combinada: **uma tarefa por vez, testes verificáveis, registro no diário**.

## 1. Experimento A/B de abertura (06/11 23:00 — Veigar 11/13/7, 57k de dano, DERROTA)
- **Objetivo:** ver se uma abertura narrativa (conflito/pergunta real nos primeiros 15 s) é melhor que a abertura do método atual, sem mexer no pipeline.
- **Resultado técnico:** as duas prévias foram feitas e conferidas (duração, 1920x1080/60 fps, áudio presente, fala real no começo de B, posição dos cards).
  **Qual é melhor ainda não foi decidido** — depende da avaliação do Bruno.
- **Prévias (não publicadas):**
  - `C:\Users\brunn\Videos\bruntosta-pipeline\saida\experimentos\previa_A_metodo_atual.mp4` (75,2 s)
  - `C:\Users\brunn\Videos\bruntosta-pipeline\saida\experimentos\previa_B_narrativa.mp4` (86,8 s)
  - Cópias leves (720p, para celular): `…\saida\experimentos\celular_previa_A_metodo_atual.mp4` e `…\celular_previa_B_narrativa.mp4`
- **A:** double kill dos 31 min + "11/13/7 · 57K DE DANO" → "FASE DE ROTAS" → partida em ordem. Defeitos vistos: ~3 s de tela preta e palavrão aos ~5 s.
- **B:** 0–9 s Barão inimigo (24 min) + fala real "a gente ainda ganha esse jogo" + morte + "não dá pra costurar de volta!"; pergunta "DÁ PRA VIRAR UM JOGO ASSIM?" aos 15,2 s; depois o começo da partida com falas reais. Limitação: TAB aberto por ~15 s no contexto.
- Dados usados: 5 arquivos copiados do backup para `trabalho/experimento_abertura_0611/` (momentos, kda, riot, transcricao, projeto). Script do experimento: `trabalho/experimento_abertura_0611/previas.py` (só chama funções existentes).

## 2. Código alterado nesta sessão e testes
| Arquivo | Mudança | Testes |
|---|---|---|
| `scripts/processar.py` | `checar_audio()` (confere o microfone, faixa OBS a:1, em 6 trechos de 30 s; para se mudo ou sem faixa; falha de medição também para) + modo `--checar-audio "<gravação>"` | 02:10 de 12/11 → PAROU (-91 dB) ✅ · 02:23 de 12/11 → ok ✅ · 23:42 de 10/11 → ok ✅ · `CAM_…` → PAROU (sem faixa) ✅ |
| `trabalho/experimento_abertura_0611/previas.py` | novo (experimento, fora de `scripts/`) | prévias A e B renderizadas e conferidas |
Nenhum outro script do pipeline foi alterado. O teleprompter não foi mexido.

## 3. Concluído
- Auditoria só de leitura (inventário, problemas, backup comparado).
- Etapa 1: estado real do canal conferido pela API (30 inscritos; agendados até 21/11; a versão de 28 min **não** está no YouTube).
- Checagem do microfone implementada e testada.
- Experimento A/B de abertura produzido e registrado no diário.

## 4. Pendente (decisões do Bruno e próximos passos técnicos)
- **Escolher entre a prévia A e a B** (e o que mudar em cada uma) antes de qualquer mudança definitiva no pipeline.
- **Versão de 28 min das 3 partidas de 10/11** (`saida/2026-11-10_23-42-43_3_partidas_FINAL.mp4` e `…_edicao_completa.mp4`, mesmo conteúdo): não publicar, ou publicar no lugar dos 3 longos de 16/18/20/11.
- **Cópia duplicada de 4,19 GB** (as duas acima): apagar uma só com OK explícito do Bruno.
- Correções técnicas registradas e ainda não feitas: filtro de falso TAB e troca do `scale … eval=frame` no `short_v2.py`; `montagem.render_seg` quebra com webcam 1280x720; tela preta no começo da abertura do método atual; transcrição de 06/11 falhou após 1706 s.
- Proposta de memória compartilhada (`REGRAS.md` + `ESTADO.md` + `DIARIO.md`) ainda não aprovada nem criada.

## 5. Restrições importantes (valem até o Bruno dizer o contrário)
- **Não publicar** nenhum vídeo (nem a versão de 28 min, nem as prévias).
- **Não apagar** arquivos (inclusive a duplicata de 4,19 GB) e não mexer no backup do HD.
- **Não alterar** publicações nem agendamentos do YouTube/TikTok.
- Não modificar o teleprompter. Não restaurar as regras criativas antigas durante o teste.
- Nunca mostrar `config/client_secret.json`, `config/token.json`, `config/riot_key.txt` nem chaves de API.
- Consultas ao YouTube: o `obter_credenciais()` normal regrava `config/token.json` ao renovar; para consulta só de leitura, renove o token apenas em memória.

## 6. Próxima missão planejada
**Organizar a biblioteca de referências audiovisuais.** Ponto de partida: `referencias/` (criada pelo ChatGPT em 13–14/11: `enviadas_pelo_bruno/` com `shorts/`, `videos_longos/`, `artes_cards/`, `trilhas_links/` e um `LEIA-ME.md`; `analise-11Xdx/` + `referencia-drive-11Xdx.mp4` + transcrições). Começar com um inventário só de leitura e uma proposta de organização para o Bruno aprovar, sem mover nada antes do OK. Lembrar: as referências criativas antigas do Claude ficam fora da pasta até o fim do teste.
