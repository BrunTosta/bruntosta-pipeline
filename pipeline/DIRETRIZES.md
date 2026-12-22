# Diretrizes do BrunTosta — vivas e evolutivas (versão de 21/11/2026)

Este arquivo diz **como** o canal é produzido. Ele tem três níveis, e cada regra está num só lugar:

| Nível | Onde fica | Quem pode mudar |
|---|---|---|
| **A. Obrigatórias** | `AGENTS.md` (lista numerada) | só com autorização do Bruno no chat |
| **B. Diretrizes criativas** | aqui, seção B | o coordenador adapta caso a caso; mudar a diretriz em si = perguntar ao Bruno se ela foi aprovada por ele |
| **C. Experimentais** | aqui, seção C | testar, medir, e só então promover para B (com o OK do Bruno) ou descartar |

Uma preferência pontual ("neste vídeo quero X") vale só para aquele vídeo. Ela só vira diretriz se o Bruno disser que
é para sempre ou se repetir e os dados confirmarem.

O antigo `CLAUDE.md` está guardado em `D:\bruntosta-backup\fora_do_teste` durante o teste do ChatGPT (até ~13/12).
Quando ele voltar, ele se junta a este arquivo **sem** duplicar. Os conflitos estão na seção D.

---

## B. Diretrizes criativas

### B1. Produção completa (a parte obrigatória está em AGENTS.md)
- O longo conta a partida (ou as partidas) como história: o editor escolhe o que entra. Não é colagem de Shorts
  (regra 8 do AGENTS.md). Os Shorts saem da mesma gravação.
- Shorts de 30–55 s com setup → punchline completo (brief do Bruno, 19/11). Se não houver momento bom, sai menos Short,
  com o motivo registrado no manifesto. Nunca se inventa Short.
- **Aplicação automática:** `producao.py checar` exige cada peça; `processar.py --publicar` bloqueia o que faltar.

### B1b. Autonomia editorial (Bruno, 22/11 — substitui o "100% em toda fala" como critério de seleção)
- O editor (Claude) decide cortes, duração, número de episódios e formato pelo material, pela narrativa, pelo
  entretenimento e pelos dados do canal. Objetivo: o melhor vídeo para o público, não preservar a gravação.
- Origem do "100%": brief de 19/11 ("100% … SEMPRE que ele ou as IAs estiverem falando"). O sentido era VELOCIDADE
  (fala nunca vai em time lapse); o pipeline leu como "nenhuma fala pode sair" e os longos foram para 19–25 min por
  partida. Continua valendo: fala que entra vai a 100% e nunca é cortada no meio da frase.
- Analytics orienta, não manda (28–90 dias até 21/11: CTR 1,57%; abandono forte em 30–60 s; quase nenhuma visualização
  vinda dos Shorts; pouca recorrência; BR 52%, homens 25–34; dias úteis 18–22 h de Brasília).
- Cada edição traz uma proposta com justificativa curta; o Bruno aprova o resultado (publicar = "aprovado").
- Ferramenta: `scripts/corte_editorial.py` (trechos escolhidos → roteiro editado que o longo_dia renderiza).

### B2. Qualidade audiovisual e revisão entre IAs
- Todo vídeo renderizado passa por `estudio.py revisar` (o Gemini assiste, o Codex critica o parecer do Gemini e os fatos).
- Cada crítica recebe uma decisão: **aplicado / rejeitado / adiado + motivo** (`trabalho/estudio/<video>/tratamento.json`).
- Defeito real visto pelo coordenador (ex.: jogada borrada, legenda sem sentido, privacidade) é marcado `"bloqueia": true` e só
  passa depois de corrigido.
- As IAs erram: o Gemini já inventou segundos que não existem, e o Codex já misturou lances de vídeos diferentes. Por isso o
  coordenador **olha os frames** antes de aprovar e não confia só na nota.
- **Aplicação automática:** `estudio.py` gera o tratamento; `producao.py checar` não conclui com crítica pendente ou defeito aberto.

### B3. Melhoria contínua e identidade
- O Diretor de Referências (`referencias.py`) estuda vídeos de outros criadores para aprender técnica, nunca para copiar. O
  resumo do `referencias/biblioteca/GUIA.md` entra em toda revisão do Codex.
- Cada lote mistura o formato que está funcionando com 1 experimento registrado (ver seção C).
- A identidade que fica: reação real do Bruno com o gorro, Rita e Gomes, humor de verdade, partida real.
  Visual em `config/identidade_visual.md`.
- Edição leve: nada que esconda a jogada (HUD, luta, webcam).

### B3b. Aprendizagem editorial por referências externas (Bruno, 22/11 — flexível, evolui com o uso)
- **Para quê:** ampliar o repertório e a decisão criativa do editor estudando vídeos de outros criadores (LoL primeiro,
  gaming em geral também). Não é fórmula nem lista de efeitos obrigatórios.
- **O que observar, quando fizer sentido:** abertura, retenção, narrativa, humor, ritmo, cortes, legendas, música,
  efeitos e como entram comentaristas ou co-apresentadores (ideias para a Rita e o Gomes).
- **Ferramentas à escolha do coordenador:** Gemini (assiste pelo link público), Codex (lê e sintetiza texto), o próprio
  Claude (transcrição, frames pontuais, dados da API) ou outra ferramenta disponível, conforme cada caso.
- **Honestidade sobre quem viu:** cada análise registra quem assistiu ao vídeo e quem só leu texto, imagem isolada ou
  parecer de outra IA. O Codex que sintetiza análises do Gemini não "viu" o vídeo e não é apresentado assim.
- **Sem quantidade mínima** de referências por produção, nem cadência fixa. Estudar quando ajudar a decisão.
- **Do estudo ao vídeo:** técnica promissora vira experimento (seção C), com hipótese e forma de medir, e só é usada
  quando serve àquela partida. Nada de copiar estrutura, bordão, visual, miniatura ou marca de alguém.
- **Limites:** a identidade do BrunTosta vem primeiro (reação real, Rita e Gomes, partida real). Respeitar direitos
  autorais e os termos de uso. Análise por link ou por trechos, sem baixar vídeo completo quando isso basta. Nenhum
  material de terceiros entra nos nossos vídeos. Vale para as produções novas (o lote da live de 22/11 não muda).
  Publicar continua exigindo o "aprovado" do Bruno.
- **Registro:** `referencias/biblioteca/<id>.json` (análise + quem fez), `GUIA.md` (síntese) e `referencias/REGISTRO.md`
  (consultadas, técnicas, experiências promissoras; `referencias.py registro`). Ideia promissora:
  `referencias/biblioteca/experimentos.json`.

### B4. Informação de gameplay (runas, itens, build)
- Mostrar quando ajuda a entender o lance: runas no início (sem os itens), item completo no minuto real, build final no fim.
- Nos Shorts, só quando explica a jogada (ex.: o item que acabou de fechar antes da luta). Contexto quando precisa,
  entretenimento sempre.
- Só dados reais: Riot (match-v5 / API da partida) e Data Dragon. A IA de imagem nunca desenha ícone ou estatística.
- **Aplicação automática:** `overlays_build.py` (longo e Short, qualquer partida); `fatos_riot.py` barra texto que contradiga a
  Riot (multikill, first blood, resultado); `producao.py` confere KDA e campeão.

### B5. Rita e Gomes
- Naturalidade e rapidez antes de tudo: responder quem chamou, opinar e discordar quando há motivo, ficar quieto quando a
  partida pede, sem virar sequência de perguntas.
- Linguagem de LoL BR real: "morreu", "tomou a kill", "pegou a kill". Nunca "abatido", "eliminou" ou "abate".
- Itens e build só com dado oficial (Data Dragon da atualização atual, API da partida ou ferramenta do Claude). Na dúvida,
  "vou conferir", e não um chute.
- **Aplicação automática:** `coach_live.py` (`REGRA_LOL`, roteiros de vocabulário), `conhecimento_lol.py`, `partida.py`
  (fatos com os termos certos, desfazer venda não é compra). Interruptor: `setx COACH_LIVE_FATOS 0`.

### B5b. Conversa natural com o Bruno e o público (Bruno, 22/11 — evolutiva, ajustar pelos resultados)
- Rita e Gomes são mais que comentaristas: conversam sobre LoL (o principal) e sobre qualquer assunto que o Bruno ou o
  chat trouxer (filme, livro, tecnologia, filosofia, cotidiano, vida). Profundidade e tamanho seguem o momento da
  partida e o interesse de quem conversa; sem cota de palavras nem de respostas por minuto.
- Personalidades próprias e independentes: discordam do Bruno, do chat e entre si, com argumento e humor, e mudam de
  ideia diante de bom argumento. Ninguém tem a verdade absoluta. Nada de assistente genérico concordando com tudo.
- Honestas: dizem quando não sabem, não inventam experiência pessoal real, assumem que são IA quando o assunto surge.
- Assunto que não cabe na live: limite educado + outro tema. Nunca silêncio inexplicado nem desculpa inventada.
  Proteções de segurança dos modelos são respeitadas, nunca contornadas.
- Público real: pergunta legítima não some em silêncio. Pode esperar o momento certo (luta) e repetida pode ser
  agrupada, mas tudo fica registrado com motivo. Elas reconhecem a quem a pergunta foi dirigida, acompanham o
  contexto e perguntam de volta quando cabe. Nem toda mensagem exige resposta imediata. Proibido: conta automatizada,
  mensagem fabricada, audiência simulada.
- **Aplicação:** `diretor_chat.py` (fila sem perda, nova tentativa pela outra IA, "respondida" só quando toca) e
  `CONVERSA_LIVRE_BLOCO` no `coach_live.py`. Interruptores: `setx COACH_LIVE_DIRETOR 0` e `setx COACH_LIVE_CONVERSA_LIVRE 0`.
  Placar e momentos: `scripts/interacoes_live.py metricas|momentos`. Plano e critérios:
  `referencias/AUDITORIA_INTERACAO_LIVE_2026-11-22.md`.

### B6. Engajamento (convidar, nunca implorar — decisão do Bruno de 10–11/11, mantida)
- Uma pergunta natural para a comunidade no título, na descrição ou no fim ("Rapaziada, vocês dariam esse flash?").
  "Rapaziada", "galera" e "chat"; "tropa" só raramente.
- Convite à inscrição depois do clímax e ligado à série, nunca no gancho e nunca com seta, sininho ou "POR FAVOR".
- Nada de roteiro artificial: a pergunta sai do que aconteceu na partida.

### B7. Publicações
- O processo é: preparar → prévia → "aprovado" do Bruno → agendar → conferir na plataforma → registrar links → acompanhar.
- YouTube pela API (`processar.py --publicar`). TikTok pelo TikTok Studio, com o mesmo Short em QUALIDADE ORIGINAL
  (1080x1920, preferência do Bruno de 22/11; nada de cópia leve só por limite de ferramenta), às 20:00 de Lisboa, selo de IA.
  Sem API oficial ligada, o Bruno arrasta o arquivo e o coordenador prepara arquivos + legendas + horários em
  `saida/tiktok/<data>/`. Postar no TikTok exige aprovação específica. Facebook ainda não tem integração.
- O MASTER publicado fica no PC (regra 5). O `publicar_youtube.py` não apaga mais nada depois do upload (22/11).
- Metadados de vídeo já no canal (título, descrição, capa) podem ser melhorados com dados, backup e "aprovado". O vídeo em
  si nunca é apagado, cortado ou reenviado.
- Acompanhar o desempenho com `scripts/metricas.py` 48–72 h depois. Dado medido e hipótese ficam separados.

### B8. Armazenamento
- Originais (`entrada/`), versões aprovadas e lotes nunca são apagados sem autorização. Apagar = Lixeira (`reciclar.py`).
- Versões intermediárias (v2 de longo, cópias leves, `trechos/`) são listadas por `estudio.py armazenamento` e
  `storage_manager.py`. A limpeza só acontece com o "aprovado" do Bruno.
- Cada versão nova é um arquivo novo (`_v2`, `_v3`, `_build`); o original nunca é sobrescrito.

---

### B9. Pacote de referência: live de 06/12 (registrado 07/12, a pedido do Bruno)
Use este pacote como ponto de partida das próximas produções. Ele não é outro pipeline: são os mesmos motores, só que
agora com o que já foi testado. Só entra aqui o que o Bruno aprovou. O que ele ainda não aprovou está em C (hipóteses).
Os arquivos ficam em `trabalho/producao_2026-12-06/` e em `saida/producao_2026-12-06/`.

**Efeitos e animações reaproveitáveis (onde estão):**
- Cartões HyperFrames (`cartoes_v2.py`):
  - runas (6,2 s) e fim de partida com os dados da Riot;
  - item por cima do jogo (webm transparente, entra no instante da compra pela timeline da Riot, com som de power-up);
  - CTA de pergunta: `cta(nome, kicker, pergunta, sub)`. Exemplos: "VEIGAR ADC É ROUBADO OU É SKILL?" no meio,
    "HOJE TEVE OUTRA · comenta QUERO" e "A RITA FICA OU O GOMES VOLTA?" sobre o banner desfocado no fim.
- No longo (`montar_p3.py`):
  - tags ASS em Anton com o dado da Riot ("3:15 · MORREU PRA CAITLYN", "TRIPLE KILL", "MAIOR DANO DA PARTIDA · 51.318");
  - zoom de 1,12 a 1,3 nos lances do gancho;
  - replay lento a 0,6×, com a tag "REPLAY · IDEIA DA RITA";
  - time lapse no silêncio, com música licenciada;
  - quadro congelado e desfocado sob o CTA final.
- Nos Shorts (`shorts06.py`):
  - layout 1080x1920 com o jogo recortado seguindo o movimento, o rosto num círculo com anel dourado e o gancho no topo;
  - chips com dados da Riot, contador de kills ("8 VEZES"), replay lento e a pergunta no fim;
  - a fala da Rita em rosa, com o chip "RITA · IA";
  - aceita duas fontes (VOD da live e gravação local).
- Áudio e legenda:
  - legenda palavra por palavra em blocos de até 4 palavras;
  - trechos intermediários em PCM, com o AAC só no final (senão a legenda deriva);
  - `tirar_eco()` nas janelas da Rita;
  - sincronia VOD ↔ local pelo envelope do áudio (`sincronizar.py`). Na live de 06/12, VOD = local + 5418,39 s.
- Capa cartoon: `saida/producao_2026-12-06/capas/cartoon/compor.py` mais `agentes.codex_imagem`.
- Os módulos limpos destes motores estão publicados em github.com/BrunTosta/bruntosta-ia-studio.

**Decisões aprovadas (quando, o quê, por quê):**
- **06/12 ~23:50, "Aprovado": 8 Shorts da live**, agendados de 12 a 19/12 (YouTube às 21:00). Trechos de origem:
  - gomes: V 5393,7–5412,8 (o pedaço do lobby saiu por privacidade);
  - piada: V da morte pro Lucian aos 3:29;
  - morgana: 8 kills, com contador;
  - soraka: 7 kills + triple, V 3944,0–3970,5;
  - fuga: L 34,4–81,8 + replay;
  - edit: L 370,0–382,4 + L 267,2–282,0;
  - ingles;
  - lucian.

  Por quê: o diagnóstico de 03/12 mostrou que Short de conflito com a IA dá 2× curtidas e 3× inscritos.
  Cada Short termina com uma pergunta de verdade.
- **06/12, "publique tbm tiktok e instagram":** TikTok e Reels às 20:00 nos mesmos dias, legenda = título + pergunta +
  hashtags, sem selo de IA.
- **07/12 ~00:40, caminho do TikTok/Instagram pelo Metricool** (o Chrome só sobe arquivos de até 10 MB):
  1. vídeos no Drive, em `bruntosta-metricool`;
  2. o Bruno abre o link e depois fecha;
  3. Instagram com publicação automática.

  O LinkedIn é pago no Metricool, então o Bruno publica à mão (07/12).
- **06/12, correções pedidas pelo Bruno:** "a legenda não acompanha a fala" levou à legenda com trechos em PCM.
  "A Rita está com eco" levou ao `tirar_eco`, e a causa (OBS/headset) ainda não está confirmada.
- **07/12, capa cartoon: restrições ditas pelo Bruno** (valem como regra; o estilo em si ainda é hipótese):
  - um universo de desenho diferente por capa, inspirado só no estilo;
  - o rosto REAL da CAM, pequeno e integrado, sem tampar a cena e com expressão boa ("pareço uma foca" foi reprovação);
  - a cena usa elementos REAIS da partida: os campeões que ele matou viram os bonecos caídos;
  - ser proativo nisso.
- **07/12, "Aprovado": post 1 do LinkedIn.** Tom emocional (Parte A da entrevista). Abertura: "Sou brasileiro e conduzo
  autocarros (ônibus) em Portugal". Links completos com https://. Pede dicas para o canal e para o repositório.

**O que deu retrabalho (evitar):**
1. A gravação local começou 17 min atrasada, e 70% do longo saiu do VOD (CAM pequena, sem zoom). Solução: ligar no OBS
   "Iniciar gravação automaticamente ao transmitir".
2. A legenda foi atrasando até 0,8 s, porque o AAC de cada trecho somava atraso. Usar PCM nos trechos.
3. O cartão de item caiu na intro, porque o tempo da fonte também existia no gancho. Os trechos `g_`/`i_` ficam fora do
   mapa de cartões.
4. O Short do Gomes tinha o lobby do cliente (privacidade). Varrer pré e pós-jogo SEMPRE.
5. A legenda mostrou "let" em vez de "late" quando a palavra caiu no fim do bloco. A correção precisa valer por palavra,
   não só pela frase.
6. Capa cartoon: a v1 tampava tudo e a v2 tinha cara de foca e soldadinhos genéricos. Errei por não usar dados da partida
   desde o início.
7. Publicação:
   - TikTok pelo Chrome: limite de 10 MB;
   - o compartilhamento do Drive pelo agente foi bloqueado;
   - o Instagram foi trocado para manual por um mal-entendido (era o LinkedIn).
8. Código:
   - `\N` em string Python sem barra dupla quebrou o `shorts06.py`;
   - o `drawtext` do ffmpeg com caminho do Windows quebrou;
   - baixar só um trecho do VOD falhou: baixar o VOD inteiro (`yt-dlp -N 8`).

**Referências externas (consultadas em 07/12; nada instalado nem copiado):**
- **tailerchimchar/ai-video-editor:**
  - os candidatos saem de sinais baratos: pico de áudio, palavra de hype no Whisper, kills com o tempo exato da API da Riot;
  - uma chamada de IA dá nota de hype, engraçado e história para cada candidato, com o motivo;
  - a janela muda pelo tipo de evento: kill = mais celebração, teamfight = mais preparação, piada = margem antes e depois;
  - registra cada ajuste manual para recalibrar as janelas padrão.
- **iyansr/gaming-clip:**
  - sugere cortes com título, nota e motivo;
  - na prévia, o usuário ajusta início e fim antes de renderizar;
  - a prévia usa o mesmo código do render final;
  - tem um campo de teaser/cold open para a abertura.
- **Reddit r/SideProject** (bot de cortes da Twitch): não abriu, o site bloqueia leitura automática. Não foi usado.
- Para nós: já fazemos os sinais da Riot e do Whisper. O que vale testar está em C (hipóteses 07/12).

## C. Experimentais (ainda não validadas — testar antes de virar diretriz)

| Experimento | Estado | Como validar |
|---|---|---|
| Fatos oficiais de itens + ficha da partida para a Rita e o Gomes | implementado; testado sem jogo | numa partida real: `latencia_coach.py` + ouvir se acerta os itens |
| Medição de latência e de CPU/GPU na live | implementado | primeira live com o `monitor_recursos.py` |
| Chip de build nos Shorts | testado numa cópia | usar em 1 Short de um lote e comparar a retenção |
| Selo "checagem da Riot" (quando a IA erra um fato) | no longo da MF v3 (não publicado) | comentários e retenção do longo depois de publicado |
| Encerramento padrão (cartão final + "próximo vídeo") e "whoosh" suave | amostra em `saida/identidade_amostra/` | OK do Bruno, depois testar num longo |
| CTR dos longos (B10): capa = conflito, título completa; depois 2 capas com o mesmo título | regra aplicada a partir do longo da live 12/12 | CTR + retenção 0–30 s em 7 e 28 dias, mesmo período de comparação; uma variável por vez; registro em `config/experimentos_ctr.md` |
| Replay curto em câmera lenta (guia de referências) | 1º uso 22/11 no longo da live (luta do Sylas a 60%, rótulo "▶ REPLAY · CÂMERA LENTA"; sem rótulo o Gemini leu como tempo morto). Ferramenta: `{"replay": [...]}` no corte_editorial | retenção nesse trecho no Analytics |
| Longo de várias partidas como uma história (corte editorial) | 1º uso 22/11: 2 vitórias em 12,5 min (partes renderizadas e juntadas; `trabalho/dia_2026-11-22/juntar.py`) | retenção média x longos de 23–25 min |
| Efeitos da Riot adiantados (`riot_atraso_s` no LONGO_CFG) | 22/11: a Riot registrou kill/morte ~3 s depois da tela; medido e usado 3,0 s | medir em toda produção nova (1 kill na tela x efeito) |
| Miniatura ilustrada pelo Codex com o rosto real | aprovada pelo Bruno em 21/11 ("melhor até agora"); falta o CTR | promover quando houver CTR medido |
| Diretor do chat + conversa livre (B5b) | implementado 22/11, testado offline (laço real com Rita/Gomes simulados) | 1.ª live: `interacoes_live.py metricas` → tocadas ≥85% (antes 60%), 0 perdidas sem motivo, opinião do Bruno |
| Espectador recorrente (nome público, nº de lives; 90 dias; `!esquecer`) | proposto (etapa 3) | OK do Bruno sobre privacidade → implementar |
| Pesquisa de referências (B3b) | sem cadência fixa desde 22/11: o coordenador estuda quando ajudar a produção | ver se as técnicas testadas mudam retenção/CTR |
| Configurações por partida (`LONGO_CFG`, `SHORTS_CFG`) | 1 produção de teste (Veigar 20/11) | mais 1 produção sem defeito |
| Legenda estilo D (Kinetic + HUD): progressiva 2–4 palavras, etiqueta do falante, acima da barra de habilidades + efeitos só com evento da Riot | **aprovada 21/11 como opção ligável** (`scripts/legenda_d.py`; liga com `"legenda": "D"` no LONGO_CFG ou `setx LEGENDA_ESTILO D`). Testada no longo MF inteiro: 0 sobreposição, 24 efeitos da Riot, +0,5% no render; com ela desligada o ASS sai idêntico ao de antes | 1.º longo novo com D → retenção nos 30–60 s iniciais e opinião do Bruno → promover a padrão |
| Borda vermelha de "pressão" pela fala do Bruno | desligada (sugestão sem OK; o jogo já pinta a borda quando a vida está baixa) | só se o Bruno pedir |
| Enquadramento por alvos nos Shorts (`scripts/enquadramento.py`, liga com `setx SHORTS_CAMERA alvos`): Bruno + inimigo que leva dano/perto/na kill, câmera que antecipa 1 s, sem tranco | medido 21/11 em 10 trechos dos Shorts de 19/11: alvos visíveis 96,9% → 98,8%, Bruno fora do quadro 20 → 6 amostras, menos zoom-out à toa em 8 de 10; comparação em `saida/enquadramento_2026-11-21/`. Limite: só vê quem tem barra de vida (não vê alvo invisível, minion/torre/monstro, aliados) | OK do Bruno no vídeo de comparação → usar nos Shorts da próxima produção |
| Abertura narrativa de 10–20 s (Rita/Gomes) sobre algo que aconteceu na partida | planejada (etapa 3) | depende de: fatos da partida (Riot + falas) → roteiro curto → voz. Voz em pós-produção ainda não existe no pipeline (a Rita e o Gomes falam ao vivo no coach); testar primeiro com fala real deles já gravada |
| Conteúdo no respawn: curiosidade verificada, motivo da morte, "hora do inglês" ocasional | planejada (etapa 4). Já acontece solto ao vivo (19/11: "Sara Fortune", "Choque e Pavor", saudação em inglês) | lista curta de curiosidades conferidas por campeão + gatilho de morte no `coach_live.py`; no máximo 1 por morte, nunca em luta |
| Ligação Shorts → longo e recomendações (tela final, cards, vídeo relacionado do Short) | planejada (etapa 5). Limite: a API do YouTube não define tela final, cards nem "vídeo relacionado" → é no YouTube Studio (à mão ou pelo Chrome com "aprovado") | reservar os últimos 10 s do longo (Bruno 17/12; antes 20) sem caixa nem círculo desenhados; medir visualizações vindas dos Shorts (hoje: 2) |
| Horários de teste (ancorados em Brasília, `textos.py` `HORARIOS_TESTE`): longo dia útil 22:00, fim de semana 16:00, Short 23:30 (Lisboa, inverno; no verão europeu +1 h sozinho) | ligado 21/11 só para lotes NOVOS (o longo da MF de 27/11 20:00 ficou como estava) | 4–6 publicações → comparar visualizações nas 24 h com as de 20:00/21:00 |

**Sinais positivos (elogio do Bruno = direção certa, não regra):** time lapse nos silêncios, música de fundo na abertura
complementando o vídeo, evolução geral da edição (21/11). Mantém enquanto fizer sentido; não refazer o que funciona.

---

- **Hipóteses do pacote 06–07/12 (NÃO aprovadas; testar e medir antes de virar regra):**
  - **Gancho do longo P3 v3:**
    - previsão do minuto 2 (V 4477,3–4482,7);
    - 3 provas com zoom de 1,3: triple L 239,0–244,3, fuga L 64,0–70,1, "parece edit" L 376,9–382,4;
    - runas, e às 28 s já está na rota (antes era 49 s);
    - medir a retenção aos 30 s contra os longos anteriores.
  - **Gancho "promessa → dúvida → prova" no Short "Parece EDIT"** (07/12):
    - a promessa: V 4471,2–4482,7, "nada disso vai ajudar eles… eu fico forte no late game";
    - a dúvida: a morte aos 3:15, V 4549,0–4551,3, "Aqui não deu";
    - depois, o Short original igual.

    Esperando a escolha do Bruno.
  - **Estilo "Paranoia" nos Shorts** (07/12, Bruno: "melhor shorts até agora"; aprovado como estilo, falta medir):
    - script: `trabalho/producao_2026-12-06/amostra_paranoia.py` (reaproveita o shorts06);
    - amostra: `saida/producao_2026-12-06/shorts/short_morgana_ESTILO_PARANOIA_15s_AMOSTRA.mp4`;
    - fala real do Bruno com o HUD "RITA · CAM 01" (REC, relógio REAL da partida);
    - kills a cada 2 batidas: 0,40 s a 2,5x e depois 0,60 s a 0,5x, centrado na kill;
    - selo "CAMPEÃO Nx" que bate, com flash, glitch RGB no corte e cor por trecho (roxo → frio → vermelho);
    - quadro branco final com a frase DELE e a pergunta;
    - horário da kill = Riot sincronizado −0,65 s (medido na tela pelo anúncio). Conferir quadro a quadro em cada partida nova;
    - selo abaixo do anúncio de kill (MarginV 500);
    - nada de caixa de "alvo" fixa: ela não segue o campeão;
    - música só da biblioteca do YouTube com licença conferida. No TikTok, sem ela (a licença não cobre);
    - referência: youtube.com/watch?v=4_YzMI2pPY8 (só técnica; música HEARTSTEEL e código deles não usados).
  - **Capa cartoon** (estilo Toy Story com os campeões caídos): testar no "Testar e comparar" contra a capa realista.
  - **Do ai-video-editor:**
    - nota de hype/engraçado/história com motivo para cada candidato a corte;
    - janela de corte por tipo de evento;
    - registrar os ajustes que o Bruno pede para recalibrar as janelas.
  - **Do gaming-clip:** prévia curta só da abertura (os 15 s) antes de renderizar o resto, como foi feito em 07/12.

## D. Conflitos que precisam de decisão do Bruno (nada foi mudado)

1. ~~**Duração do longo**~~ — RESOLVIDO 22/11: sem duração fixa; o editor decide (B1b).
2. **Estilo de capa:** o `CLAUDE.md` antigo descreve a capa v2 (recorte com rembg + splash). Em 21/11 o Bruno aprovou a ilustração
   do Codex com o rosto real. A v2 sai de linha?
3. **Agentes do OpenBot:** as instruções antigas (Shorts de 15–30 s, longo de 8–12 min, capa "roxo e preto") contradizem o atual.
   Foram reescritas apontando para AGENTS.md + este arquivo, mas só entram em uso depois de reimportadas no OpenBot.
4. **"Não copie o estilo usado antes" (AGENTS.md, teste do ChatGPT):** vale só para o teste até ~13/12? Ficou como está.
5. **TikTok "20:00, 1 h antes do YouTube" (B7) x Short no YouTube às 23:30 (teste de 21/11):** o TikTok vai para 22:30 ou fica às 20:00?
   Nada foi mudado no TikTok.

6. **Seleção de campeão na abertura (27/11, pedido do Bruno: lupa + Rita comentando a composição) x Muse 14/12 ("abrir
   com o payoff; cortar seleção e runas"):** recomendação do Claude, pelos dados (metade sai em ~40 s): payoff nos 0–30 s;
   a seleção vem depois, curta (até ~10 s), só se a fala da Rita nela paga mais tarde na partida.
7. **Gomes (B5, Bruno 01/12: Rita + Gomes juntos) x Muse 14/12 ("a Rita é a única IA do canal"):** recomendação: nos vídeos
   a Rita é a personagem (título, capa, cor, bordões); o Gomes não entra na embalagem. Se ele continua nas calls/live é
   decisão do Bruno.
8. **Legenda dos Shorts (09/12: só na área da CAM, menos poluição; Short v2 aprovado) x Muse ("legendas grandes palavra por
   palavra"):** recomendação: manter o v2 e testar 1 Short com legenda grande palavra por palavra, medindo % assistido x
   deslizado. Nos longos continua sem legenda queimada; a cor da Rita vai na plaquinha com nome/ícone quando ela fala.

---

## Como estas diretrizes evoluem
1. Mudança proposta → entra em C com hipótese e forma de medir.
2. Testada num lote → resultado no `config/diario_chatgpt.md` (dado medido x opinião).
3. Promovida para B só com o OK do Bruno, ou descartada com o motivo.
4. Obrigatórias (A) só mudam com o "autorizado" do Bruno.
5. Cada mudança entra no registro abaixo.

### Registro de mudanças
- 21/11: criação, juntando as decisões de 10/11 a 21/11 (produção completa, revisão entre IAs com tratamento, fatos da Riot,
  overlays, vocabulário da Rita e do Gomes, TikTok junto, armazenamento).
- 21/11: amostra do estilo D feita (horizontal + vertical); aguarda OK do Bruno.
- 22/11: autonomia editorial (B1b); "100% em toda fala" deixa de ser critério de seleção (só de velocidade); D1 resolvido.
- 22/11: B5b conversa natural + diretor do chat (fila sem perda); plano em referencias/AUDITORIA_INTERACAO_LIVE_2026-11-22.md.
- 22/11: B7 — TikTok em qualidade original (envio manual preparado); MASTER publicado não é mais apagado; prévia remota pelo Drive (`previa_remota.py`).
- 22/11: B3b, aprendizagem por referências externas (flexível, sem quantidade mínima, registro de quem viu o quê); só para produções novas.
- 22/11: primeira produção com autonomia editorial (live 22/11): 1 longo de 12,5 min + 3 Shorts; replay, longo multipartida e atraso da Riot em C.
- 21/11: D aprovado como opção ligável e integrado (`legenda_d.py`); enquadramento por alvos nos Shorts (opção); horários de teste
  nos lotes novos; etapas 3–5 (abertura narrativa, respawn/inglês, recomendações) entram em C como planejadas.
- 21/11: entram em C a legenda progressiva, as 3 direções visuais da legenda e as animações contextuais; sinais positivos anotados.

- 07/12: entra B9 (pacote de referência da live de 06/12) e as hipóteses do pacote em C.
- 13/12 (Bruno, 14/12: "aplica"): entra B10 (CTR dos longos, auditoria 13/12); substitui a regra "Rita/IA não vão no título"
  da skill canal-crescimento; experimentos de CTR em C e registro em `config/experimentos_ctr.md`.
- 14/12: B10b (estilo do canal do Muse: Rita x Bruno, kaizen, edição do longo, Rita personagem, Shorts); conflitos D6–D8.
- 14/12: "Conferência antes de pedir o aprovado" (Kaizen do lote 15/12): 8 checagens nascidas dos erros da rodada; AGENTS regra 12.

<!-- PARA_AGENTES: resumo que o estudio.py manda ao Gemini e ao Codex em toda revisão/embalagem (manter curto) -->
REGRAS DO CANAL BRUNTOSTA (League of Legends, o Bruno joga ADC; a RITA é a única IA do canal desde 16/12, o Gomes saiu; webcam com reação real):
- Português do Brasil, gíria real de LoL: kill, double/triple/quadra/penta kill, first blood, outplay, farm. NUNCA "abate",
  "eliminação", "abatido"; nunca KDA entre parênteses.
- Só fatos reais: nada de kill, multikill, first blood, dano, item, resultado ou fala que não esteja nos FATOS/dados da Riot
  ou no vídeo. Na dúvida, não afirme.
- LONGOS (CTR, 13/12): a CAPA mostra o conflito (1 rosto grande + 1 elemento do jogo + até 3 palavras); o TÍTULO completa
  a história = [IA/personagem] + [ação/conflito] + [risco]. Nunca repetir na capa palavras do título. Proibido título de
  resultado puro (dano, promoção, virada, "perdi") sem personagem nem tensão, e capa genérica ("DANO ABSURDO", "CARREGANDO").
  Conflito central: Rita (a IA de coach) x Bruno. Diga "minha IA"/"IA de coach" (estranho não conhece "Rita" sozinha). Shorts no YouTube terminam com #Shorts. Convidar,
  nunca implorar: no máximo uma pergunta natural para a comunidade ("rapaziada", "galera", "chat").
- B10 BLINDADO (18/12): capa com o ROSTO REAL do Bruno, SEM óculos escuros (nunca só Veigar ilustrado/robô); zero spoiler
  de vitória/derrota no título ("terminaram em vitória", "fui promovido"); zero placar entre parênteses ("(17 kills, 11
  mortes)"); pergunta de sim ou não nas 2 primeiras linhas da descrição; nada de "ativa o sininho". Longo abre com 0 s de
  seleção de campeão antes de 0:30 (D6). Trava: scripts/textos.py validar_embalagem_b10().
- Edição leve: nada que esconda a jogada, o HUD ou a webcam. A webcam gravada no jogo fica como está (não pedir para borrar
  o fundo). A voz da Rita é identidade do canal (não sugerir tirar).
- Nunca mencionar a empresa onde o Bruno trabalha, a companheira dele nem dívidas.
- Critique com segundos REAIS do vídeo; se não tiver certeza do tempo, não invente.
<!-- FIM_PARA_AGENTES -->

## Melhorias de 09/12 (Bruno: "pode fazer tudo que você disse que faria pra melhorar")
- **Gancho do longo ≤ 8 s:** fala forte do Bruno + número + promessa, e já entra na partida. O vídeo de 09/12 (MiySgvNdDYs) saiu com 13,5 s: comparar a retenção dos primeiros 30 s dele com o próximo.
- **Respawn calado sai:** `scripts/tempo_morto.py` acha tela cinza (saturação < 70) com microfone calado (0:a:1 < -40 dBFS) e `aplicar()` tira os trechos dos segmentos. Respawn com fala FICA. No vídeo de 09/12 ele achou só 3,9 s: o Codex tinha pedido para cortar respawns onde o Bruno estava falando — conferir sempre pela faixa do microfone, nunca pelo mix (o mix 0:a:0 tem o jogo alto o tempo todo).
- **REC automático:** `cenas_auto.py` (liga com a Rita) começa a gravar na seleção e para 180 s depois do fim (`COACH_REC_POS_S`), só se foi ele que começou. `COACH_REC_AUTO=0` desliga. O aviso de REC da Rita continua como segurança.
- **Higgsfield (conectado 09/12):** imagem 16:9 ≈ 0,75 crédito; vídeo de 5 s ≈ 35 créditos. Usar só em fundo/cenário (sem pessoa gerada → sem selo de IA). Fundos neutros de tela final em `assets/higgsfield/`. Gasto só com "Aprovado" do Bruno.
- **Short de conflito com a Rita:** formato webcam em cima (900 px) + jogo embaixo (1020 px), legenda só na área da CAM, gancho amarelo nos 3 primeiros segundos. Amostra: `trabalho/short_rita_sumiu_2026-12-09/`.

## Short v2: formato APROVADO pelo Bruno (09/12)
Modelo: Thebausffs "THE PROBLEM WITH MY ILLAOI..." (youtube.com/shorts/dykiaeJWp3A, 1,5 mi). Script: trabalho/short_v2_2026-12-09/render_v4.py; amostra aprovada: short_v2_3_rita_zoa.mp4.
- Momento: cruzar Riot (kills/mortes, riot.json + offset da gravação) com a fala do microfone. Preferir conflito com a Rita; evitar trecho em que quem fala é o amigo.
- Jogo em tela cheia 9:16 o tempo todo; o recorte SEGUE A AÇÃO (movimento + cor de efeito, fora do HUD), câmera suave; zoom aperta na luta. Morto = recorte parado no centro.
- Webcam flutuante: pequena no canto (300 px), borda branca e cantos redondos; cresce/treme SÓ nos momentos marcados à mão (EMOCAO/SUSTOS). NUNCA pelo volume do microfone (Bruno: "parece onda sonora, muito ruim"); grande demais = rejeitado.
- Legenda 2–3 palavras, Arial Black branca com contorno, no meio (y 1300); Rita com etiqueta "RITA" azul.
- Silêncios saem com corte seco; 18–30 s.

### Opção de estilo "placar que vira" (APROVADA pelo Bruno 16/12: "Aprova esse")
Para Short com uma virada numérica de verdade (vida, kills), não para todos. O número aparece ANTES de mudar, cresce no centro na hora da virada e volta. Números lidos do HUD quadro a quadro. Câmera abre e fecha com a luta (nenhum enquadramento > 3,5 s).
Modelo: `trabalho/placar_vira_2026-12-16/render.py`. Produção e trava: habilidade `short-lol`. Origem: Elekktro 0:52 e Nasus (issue #6).

## Longos: fim de partida dentro da moldura (Bruno 09/12, obrigatório)
O trecho de fim de partida do longo usa a MOLDURA DE PÓS-JOGO (molduras_obs.py → pos(); estilo neutro/vidro, ref. trabalho/molduras_2026-12-09/moldura_pos_jogo_v2.jpg) com o vídeo (jogo/câmera) ENCAIXADO na janela da moldura e os números reais da Riot no painel ao lado. Não usar mais o cartão roxo de números solto (etapa6 de 09/12).
- (09/12, Bruno) ZOOM QUE PEGA A CENA TODA: em todo corte vertical a "câmera do jogo" se redimensiona pela largura da luta (quem está na cena, 6–94% da energia de movimento/efeito). Cena pequena → 9:16 cheio com zoom; luta espalhada → abre até 16:9 inteiro na largura, com fundo desfocado da mesma cena em cima/embaixo. Abre rápido, fecha devagar. render_v4.py foco()/span.

### Tela final (Bruno 17/12: "Sim, muda")
- Final de **10 s** (antes 20), com o fundo inteiro: **sem caixa preta e sem círculo desenhados**. Ficam o texto à esquerda e "PRÓXIMO VÍDEO". Feito em `trabalho/lote_2026-12-15/motor.py` (`tela_final()`, `FINAL_D`); copiar dele, nunca do `montagem_2026-12-14/longo.py` nem do `etapa6.py` (versões antigas com a caixa).
- **No mesmo dia do envio**, pôr no YouTube Studio o card do próximo vídeo e o botão de inscrição (a API não faz). "Importar do vídeo" copia tudo menos o tamanho do card. O botão fica embaixo do texto, à esquerda: ele tem tamanho fixo.
- *Erro que originou:* 5 longos saíram com a caixa preta vazia por 20 s; corrigidos no Studio em 17/12.

## B10. CTR dos vídeos longos (auditoria 13/12/2026; Bruno 14/12: "aplica nos próximos longos")
Dados (Studio, 15/11–12/12): canal 1,4% em 53.231 impressões; longos 1,5% em ~39,6 mil.
"19 kills com uma IA de coach" 4,4% (1.593 impr.) · "Aprendi inglês com 2 IAs" 2,8% (6.318) · "Ganhar morrendo 15 vezes" 0,6% (3.949)
· "Veigar vs Samira / Platina 3" 0,6% (3.043) · "Perdi com quase 60K de dano" 0,4% (6.304).
Hipótese (não é causalidade; público e origem das impressões variam): IA como personagem + conflito concreto clica mais que resultado de partida.

**Regra central:** a capa mostra o conflito; o título completa a história. Nunca repetir na capa o que o título diz, nem o contrário.
- **Capa:** 1 rosto grande + 1 elemento do jogo + até 3 palavras de conflito. Nada genérico ("DANO ABSURDO", "RENDERAM",
  "CARREGANDO"). Legível no celular em 1 segundo (testar a 168x94 px); se não ler, refaz. Melhor padrão: "IGNOROU O ZED!?!"
  (personagem + erro + consequência implícita).
- **Título:** [personagem IA] + [ação/conflito] + [risco]. Ex.: "A Rita mandou eu recuar. Eu ignorei." Sem resultado puro
  ("promovido", "60K de dano", "virada"). Um idioma por público; nada de PT/EN misturado sem motivo.
  Ajuste pelos dados: os títulos que clicaram dizem "IA"/"IA de coach", nenhum dizia só "Rita" → usar "minha IA" ou
  "a Rita, minha IA" no título; "RITA" sozinha pode ir na capa se o título disser que é IA.
- **Fatos:** a dupla capa+título se adapta ao fato real da partida; número só da Riot (`fatos_riot.py`), nunca inventado.
- **Duplas modelo:** A (conflito) capa "A RITA MANDOU RECUAR" + "Eu ignorei minha IA de coach e paguei o preço no LoL";
  B (resultado/curiosidade) capa com o número real + "Uma IA foi meu coach por uma partida inteira de Veigar ADC".

**Experimento (um de cada vez):** 1) próximo longo com a regra central; 2) depois, 2 capas com o MESMO título, mudando uma
coisa só ("Testar e comparar"); 3) a abertura entrega a promessa da capa/título nos primeiros 30 s; 4) medir CTR e retenção
0–30 s no mesmo período antes de concluir; 5) registrar por vídeo em `config/experimentos_ctr.md` (hipótese, título, capa,
resultado em 7 e 28 dias).

**Edição e engajamento (apoio ao CTR):**
- Abrir com o payoff/conflito; seleção, runas e contexto no mínimo; quebra de padrão a cada 30–45 s.
- Identidade da Rita/Gomes: nome na tela + ícone + cor por falante. Nos longos sem legenda queimada (decisão 09/12): só a
  plaquinha com nome/ícone/cor quando a IA fala; nos Shorts, a legenda (área da CAM) usa a cor do falante.
- Descrição: pergunta binária nas 2 primeiras linhas + comentário fixado com a mesma pergunta + link do próximo vídeo da série.
- CTA específico no momento de maior tensão, não genérico no fim.
- Responder comentários na 1.ª hora; comentário bom vira pauta do próximo vídeo.

**Pipeline (backlog, só quando for mexer no código):** checagem automática título x capa (palavras repetidas, nº de palavras,
contraste, tamanho do rosto); métricas públicas por vídeo/Short/live em JSON versionado; nota de gancho dos primeiros 30 s pela
transcrição; candidatos a Short por conflito/humor na transcrição (9:16 com legenda nativa); registro de experimento por vídeo.

**Métricas que faltam (pedir ao Bruno quando der):** retenção 0–30 s e duração média de "Aprendi inglês", "19 kills" e
"Perdi com quase 60K"; CTR e impressões por origem (navegação, sugeridos, busca) dos mesmos; Shorts recentes (views, % assistido
x deslizado, duração média); lives (duração média no Metricool, ao vivo x replay).
Nota: o vidIQ atual é do TostaTracks, não do BrunTosta. Não conectar nada novo só para começar.

### B10b. Estilo do canal do Muse (Bruno 14/12; padrão até os números dizerem o contrário; complementa o B10, sem repetir)
**Nicho:** LoL, Veigar ADC/mid, SoloQ EUW, público BR. O diferencial é um jogador comum melhorando um pouco todo dia
(kaizen), com a Rita, a IA de coach, provocando, ensinando e errando junto. Conflito central: **Rita x Bruno** (ela manda
recuar, ele ignora e paga; ou ela acerta, ele não escuta e se arrepende). Tom: call entre amigos com LoL de fundo.
- **Capa (além do B10):** um foco só, nada visualmente cheio. A Rita pode entrar como elemento do conflito (ícone, cor,
  frase dela), sempre ligada a uma cena real do vídeo.
- **Título:** [Rita/minha IA] + [ação/conflito] + [risco/consequência]. Ex.: "A Rita mandou eu recuar. Eu ignorei." /
  "Minha IA de coach me avisou do Zed e eu não escutei".
- **Longo, edição:**
  1. Payoff/conflito nos primeiros 30 s, exatamente a cena que capa e título prometem.
  2. Contexto depois e só o mínimo (ver D6 sobre a seleção de campeão).
  3. Quebra de padrão a cada 30–45 s: zoom, corte seco, reação da Rita, texto na tela, mudança de ritmo.
  4. Trecho sem tensão, humor ou aprendizado acontecendo é candidato a corte.
  5. CTA específico no pico de tensão ("comenta aí: recuava ou ia?"), nunca genérico no fim.
- **Rita como personagem:**
  1. Identidade fixa: cor própria (Bruno branco, Rita na cor dela), nome na tela quando fala, ícone recorrente.
  2. Personalidade consistente: jeito próprio de falar, provocar e discordar.
  3. Ensina e provoca no meio da ação (frase de inglês, call, zoação na luta) com payoff imediato; nada de explicação
     longa com o Bruno morto ou na base.
  4. Erro da Rita (placar, call, leitura) aparece e vira cena: "Tá delirando, Rita?" é formato.
  5. Frases-assinatura recorrentes.
  6. Pergunta binária ligada à decisão da cena: "A Rita mandou recuar. Você recuava ou ia?"
- **Shorts:** não é corte do horizontal virado; uma ideia só. 0–2 s gancho · 2–20 s cena · 20–35 s payoff · pergunta curta da
  cena. 9:16 nativo (câmera maior, zoom no que importa), cor da Rita nas falas dela. 2–3 cenas fortes por longo, não 10
  cortes. Séries com sinal: Rita ensinando inglês na luta; Rita x Bruno em 30 s; primeira vez no voice. (Tamanho da
  legenda: ver D8.)
- **Pipeline (backlog):** legenda com cor por falante e preset 9:16 com palavra destacada; os demais itens já estão no B10.

## Áudio dos vídeos (Bruno 14/12: "áudio estático com eco, como regravado com gravador ruim" no longo de 09/12) — OBRIGATÓRIO
Medido 14/12 (`trabalho/montagem_2026-12-14/diag_audio.py`):
1. **Eco:** a voz da Rita já está DUPLICADA na gravação (cópia a 54 ms, força 0,25–0,34); a voz do Bruno não tem eco.
   Causa no OBS: a Rita entra por dois caminhos (captura do programa + captura do headset/desktop). As 3 faixas da gravação
   são a MESMA mistura (correlação 1,0), então não há faixa limpa para separar.
2. **Chiado ("estático"):** o MASTER de 09/12 passou por loudnorm dinâmico por trecho e de novo no final; o piso de ruído
   subiu de −49 para −41 dB.
Regras para toda montagem:
- Proibido loudnorm por trecho e loudnorm dinâmico em cadeia. Uma normalização só, no fim: GANHO FIXO medido (ebur128) + limitador só nos picos (`normalizar()` em `longo.py`); NÃO usar loudnorm `linear=true` para aplicar, porque ele cai sozinho no modo dinâmico quando o pico não cabe (aconteceu 14/12)
  (ganho constante). Manter estéreo e 48 kHz; AAC ≥ 256k.
- Enquanto o OBS gravar a Rita duplicada: cancelar o eco só nas falas da Rita com o filtro inverso de 54 ms ajustado fala a
  fala (`tira_eco()` em `trabalho/montagem_2026-12-14/longo.py`) e medir antes/depois com `diag_audio.py`.
- Nada de afftdn/redução de ruído agressiva (som robótico) sem comparar antes/depois.
- Antes de entregar: medir eco e piso de ruído do MASTER; se o eco da Rita passar de 0,1 ou o piso subir mais de 3 dB em
  relação à gravação, não entrega.
Correção na origem (precisa do OBS aberto e do OK do Bruno): uma só captura da Rita; gravar faixas separadas
(1 = mistura da live, 2 = microfone, 3 = Rita/Gomes, 4 = jogo).

## Conferência antes de pedir o "aprovado" (Kaizen do lote 15/12 — Bruno 14/12: "o que funciona a gente preserva; o que precisa melhorar a gente leva pra próxima edição sem repetir os mesmos erros")
Cada linha nasceu de um erro real deste lote. Roda na ordem, ANTES da prévia; falhou = corrige ou avisa o Bruno, nunca pede aprovação por cima.
1. **Técnica do MASTER** (`scripts/conferir_master.py <MASTER...>`): 1920x1080, **60 fps**, quadros repetidos < 20% (prova que é 60 real, não 30 duplicado), −14 ±1 LUFS, pico ≤ −1,0 dBTP.
   *Erro:* longos saíram em 30 fps (o `etapa1.py` de 09/12 tem `FPS = 30` e o motor novo herdou; o longo de 09/12, MiySgvNdDYs, também saiu em 30) e o pico ficou entre −0,3 e −0,9 dBTP (limitador só nas amostras). *Dava pra ver:* no primeiro MASTER, com um ffprobe. Limitador agora com sobreamostragem 192 kHz.
2. **Abertura sem tela parada:** folha de contato do 0:00–1:30 (1 quadro a cada 3 s). Nenhum trecho > 8 s de tela estática (cena Seleção do OBS, cartão, carregamento) até 1:30.
   *Erro:* no C, 0:27–1:25 ficou na cena "Seleção" desfocada com conversa por cima, justo na janela 0:19–0:30 onde os longos mais perdem gente. *Dava pra ver:* na montagem do `cfg`, olhando um quadro do início de cada trecho.
3. **Nada sai da tela sem perguntar** (AGENTS regra 12, `trava_elementos.py`): a prévia lista "O que eu tirei"; item sem aprovação trava o render.
   *Erro:* QR/meta do LivePix borrados (Claude, longos; Antigravity, Shorts) e corte por homofobia que a regra não pedia.
4. **Capas pelo Codex imagem** com briefing B10/B10b, 2 por vídeo, mesmo título; Gemini compara em 168x94. Claude não monta capa por colagem.
   *Erro:* 4 rodadas de colagem (splash + selfie de óculos + placar). *Acerto:* Codex sem rosto, o Bruno gostou.
5. **Equipe antes da prévia, no MASTER final:** `revisar` logo depois do render final e `embalar` com os títulos que vão para a prévia; a prévia mostra a nota e as pendências. Título que o Bruno vê é o mesmo que o Gemini conferiu.
   *Erro:* B/C/D revisados depois da prévia; os títulos da prévia não estavam entre os conferidos; a capa "CLIPA ISSO!" do D repete o título ("clipar a jogada") — o Gemini só pegou na checagem título × capa, feita depois. Checagem: `titulo_capa_gemini.json` (título fiel + capa sem repetir) para cada vídeo antes da prévia.
6. **Material de cada partida:** a cena do OBS mudou para o jogo em todas as partidas (quadros no meio de cada partida) e o áudio de cada trecho de Short tem fala (transcrição não é só ruído).
   *Erro:* partida 7/1/5 inteira na cena Seleção (12/12) e Short C2 com áudio só de ruído — descobertos tarde.
7. **Uma IA por lote, ou registro na hora:** quem mexer num lote escreve no relatório da rodada o que mudou antes de seguir.
   *Erro:* a Antigravity refez Shorts, capas e prévia entre 04:22 e 12:33 sem registro.
8. **Redes junto:** texto de TikTok e de Reels escrito junto com o do YouTube; checagem de música; fila do Metricool conferida (sem duplicata/conflito).
   *Erro:* os Shorts ficaram sem texto de rede.

9. **Tela final no Studio** no mesmo dia do envio, conferida reabrindo o editor (ver "Tela final").
   *Erro:* estava no checklist pós-envio e ninguém fez nem cobrou.

**Manter (deu certo):** números só da Riot e erro real da Rita virando conteúdo com texto de correção ("ERA 10/1/2, RITA"); ganho fixo + eco da Rita tratado só nas falas dela; CAM sincronizada pelo movimento da webcam quando o arquivo tem outro horário; Shorts ≤ 28 s com conflito Rita × Bruno; capas Codex sem rosto.
