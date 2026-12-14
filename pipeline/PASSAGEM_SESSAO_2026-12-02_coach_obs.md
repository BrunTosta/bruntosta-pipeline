# Passagem de sessão — 02/12/2026 (coach Rita + Gomes, OBS vertical, descarte)

Sessão do Claude que cuidou de: restauração pós-formatação (até 30/11), documentário ep. 1, coach Rita + Gomes,
OBS vertical. Ler junto: `PASSAGEM_SESSAO_2026-11-27.md` (geral) e `Novo Editor/PASSAGEM_SESSAO_2026-12-02.md`.

## 1. Rita + Gomes (coach_live.py) — estado atual
- **Como abrir**: atalho da área de trabalho "Rita + Gomes - ligar" (→ `scripts/rita_gomes.py ligar` →
  `coach_vigia.abrir_coach()`, agora com `COACH_LIVE_TRIO=1` por padrão). Desligar: atalho "… - desligar".
  **Vigia removido da inicialização (30/11)**, não reinstalar sem o Bruno pedir.
- **Tudo via Gemini** (sem crédito na Anthropic): vozes = Gemini Live (Rita Kore, Gomes Orus); a pergunta de build
  (`perguntar_ao_claude`) agora vai para `perguntar_gemini()` (gemini-3.5-flash → 3.1-flash-lite).
  `COACH_BUILD_CLAUDE=1` volta ao Claude. O teleprompter ainda usa Claude Haiku.
- **Mudanças de 01–02/12 (todas com toggle e .bak `coach_live_antes_*_2026-12-0*.py.bak`)**:
  - Gomes no mesmo nível da Rita: fala sem nome alterna Rita/Gomes (`self.vez`, `COACH_LIVE_GOMES_IGUAL`);
    se a Rita fica muda na vez dela, `cobrir_rita()` faz o Gomes responder em 3 s.
  - Identidades: Rita = coach de MACRO/decisão/mentalidade; Gomes = coach de MICRO/matchup; `PROFESSOR_COMUM`
    (ensinar o porquê, erro + correção, elogio específico, mesma voz). Hierarquia da verdade (dados > guia > memória).
  - Sem drama/histeria: escala de emoção sem grito/vogal alongada/caixa alta; Gomes deixou de ser "torcedor caótico".
  - Gomes menos chato: `Gomes.narrar()` filtra (morte do Bruno só a Rita; perda de objetivo 1/3 min; lance pequeno
    1/60 s; `COACH_LIVE_GOMES_FILTRO=0` desfaz). Sem "Brunão/Bruninho"; falar COM ele, não "o Bruno…".
  - Termômetro de voz (emocao.py, "VOZ AGORA") **desligado** por padrão (`COACH_LIVE_EMOCAO=1` religa) — suspeito
    de mudar o timbre da Rita.
  - Voz da Rita "quase masculina" (02/12 03:30): texto da identidade trocado para "claramente feminina, leve, clara,
    tom médio-agudo". **Pendente: o Bruno confirmar**; se ainda grave → trocar `COACH_LIVE_VOZ` para Aoede ou Leda.
  - Guia de campeão: `guia_lol.py` lê a base aberta `recursos/estudo_sensii/awesome-league-of-legends` (Sorena AI,
    Apache 2.0, 172 campeões). Gomes recebe build/combos/matchup no início; Rita recebe plano early e, aos 14/25 min,
    mid/late; ferramenta `guia_campeao`. Regra Riot: nunca contar recarga do inimigo nem avisar power spike dele.
  - Latência: a ficha da partida vai em silêncio para a Rita quando o Bruno começa a falar (evita a ferramenta
    `estado_da_partida`, ~6 s). Medir: `.venv\Scripts\python.exe -X utf8 scripts\latencia_coach.py 20261202`.
  - Reconexão com espera crescente (cota estourou em 02/12 por loop de 0,5 s).
- **Erro que derrubou tudo (02/12)**: `FERRAMENTAS_PAPO` reaproveita `FERRAMENTAS[0].function_declarations[0]` e `[1]`.
  Ferramenta nova em `FERRAMENTAS` vai SEMPRE no fim da lista.
- Testes: 62/62 passam (`pytest -q tests`, com `COACH_LIVE_LOG`/`COACH_LIVE_EVENTOS` apontando para TEMP).

## 2. OBS (perfil/coleção "Lives")
- Plugin **Aitum Vertical religado** (estava desativado no Gerenciador de plugins); Aitum Multistream segue desligado.
- **Cena Vertical** 1080x1920, camadas de cima p/ baixo: webcam (Cobrir 1080x640, y=0) · "Jogo lol" (captura de jogo,
  Cobrir+cortar 1080x1280, y=640) · "Navegador" = Chat Box Streamlabs (1080x672, y=1248; o Bruno colou o link) ·
  "Client 2" = cliente LoL (Ajustar 1080x608, y=640) · "Imagem" = `assets/obs/fundo_seguranca_9x16.png`.
- Cena horizontal: "Imagem 2" (`fundo_seguranca_16x9.png`, estendida) na última camada → nunca tela preta.
- Fontes de áudio (não confundir): "Audio jogo LOL"/"Audio Client lol" = áudio; "Jogo lol" = vídeo do jogo.
  Microfone "Captura de entrada de áudio" **fixo no Razer BlackShark** (antes "Padrão" e o Windows trocava p/ Kiyo).
- YouTube Studio: "Tela vertical → **Codificador**" (vertical na MESMA live). **Pendente: o Bruno colar a chave vertical
  no ⚙ do Aitum** (servidor `rtmp://a.rtmp.youtube.com/live2`, 6000 Kbps) e fazer um teste não listado.
- **Gravação vertical** ligada: `entrada/Entrada-Vertical`, começa/para com a gravação principal. Uso: só a webcam
  1080x640 do topo para os Shorts (hoje a webcam embutida é 294x166). **Pendente na próxima produção**: sincronizar
  vertical × horizontal pelo áudio e trocar a webcam no shorts.py (fallback = webcam pequena).
- Computer-use no OBS: "blocked by UIPI" enquanto `League of Legends.exe` (Vanguard) está aberto; Gerenciador de
  Tarefas aberto também bloqueia. `open_application("OBS Studio")` abre um 2.º OBS — usar o ícone da barra de tarefas.
- O OBS só grava as mudanças no arquivo ao fechar pelo X (Lives.json no disco ainda era de 26/11).

## 3. Atalho "Descartar última partida" (área de trabalho)
`scripts/descartar_ultima_partida.py`: manda a última gravação horizontal + a vertical da mesma partida para a
**Lixeira**, perguntando antes (padrão "Não"); recusa se o OBS ainda grava; avisa se a gravação tem > 6 h; log em
`trabalho/descartes.log`. `--simular` testa sem apagar. Ainda não usado numa partida real.

## 4. Outros pendentes desta sessão
- Documentário ep. 1 (`saida/documentario_ep1/`, prévia pronta): esperando aprovação do Bruno (título, capa, horário).
  Não publicar sem "aprovado".
- App/painel pessoal BrunTosta (V1: Rita, saúde do sistema, produções, aprovação, backup): proposta feita, não iniciada.
- Veigar 30/11: lembrar Bruno — crédito das faixas no Studio, TikToks 06 e 07/12 20:00, ligar Shorts ao longo.

## 5. Adendo 03–04/12 (fim desta conversa)
- 03/12: rascunhos de comentário para o Johnny Beccari (pedir dicas/ferramentas de edição de gameplay de LoL).
  Recomendado: 1 pergunta específica, citar o @ do canal em vez de link (link vira spam), comentar em vídeo recente.
  O Bruno posta ele mesmo.
- Há uma passagem mais nova de outra sessão: `PASSAGEM_SESSAO_2026-12-04_engajamento_coach.md` (diagnóstico de
  engajamento, cobrança semanal, skill canal-crescimento). Ela vale ACIMA desta onde houver conflito.
- Pendentes desta conversa continuam os da seção 4 + voz da Rita (confirmar), chave vertical no Aitum, webcam da
  gravação vertical nos Shorts.
