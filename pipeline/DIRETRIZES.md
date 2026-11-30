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

## C. Experimentais (ainda não validadas — testar antes de virar diretriz)

| Experimento | Estado | Como validar |
|---|---|---|
| Fatos oficiais de itens + ficha da partida para a Rita e o Gomes | implementado; testado sem jogo | numa partida real: `latencia_coach.py` + ouvir se acerta os itens |
| Medição de latência e de CPU/GPU na live | implementado | primeira live com o `monitor_recursos.py` |
| Chip de build nos Shorts | testado numa cópia | usar em 1 Short de um lote e comparar a retenção |
| Selo "checagem da Riot" (quando a IA erra um fato) | no longo da MF v3 (não publicado) | comentários e retenção do longo depois de publicado |
| Encerramento padrão (cartão final + "próximo vídeo") e "whoosh" suave | amostra em `saida/identidade_amostra/` | OK do Bruno, depois testar num longo |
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
| Ligação Shorts → longo e recomendações (tela final, cards, vídeo relacionado do Short) | planejada (etapa 5). Limite: a API do YouTube não define tela final, cards nem "vídeo relacionado" → é no YouTube Studio (à mão ou pelo Chrome com "aprovado") | reservar os últimos 20 s do longo sem gráfico por cima; medir visualizações vindas dos Shorts (hoje: 2) |
| Horários de teste (ancorados em Brasília, `textos.py` `HORARIOS_TESTE`): longo dia útil 22:00, fim de semana 16:00, Short 23:30 (Lisboa, inverno; no verão europeu +1 h sozinho) | ligado 21/11 só para lotes NOVOS (o longo da MF de 27/11 20:00 ficou como estava) | 4–6 publicações → comparar visualizações nas 24 h com as de 20:00/21:00 |

**Sinais positivos (elogio do Bruno = direção certa, não regra):** time lapse nos silêncios, música de fundo na abertura
complementando o vídeo, evolução geral da edição (21/11). Mantém enquanto fizer sentido; não refazer o que funciona.

---

## D. Conflitos que precisam de decisão do Bruno (nada foi mudado)

1. ~~**Duração do longo**~~ — RESOLVIDO 22/11: sem duração fixa; o editor decide (B1b).
2. **Estilo de capa:** o `CLAUDE.md` antigo descreve a capa v2 (recorte com rembg + splash). Em 21/11 o Bruno aprovou a ilustração
   do Codex com o rosto real. A v2 sai de linha?
3. **Agentes do OpenBot:** as instruções antigas (Shorts de 15–30 s, longo de 8–12 min, capa "roxo e preto") contradizem o atual.
   Foram reescritas apontando para AGENTS.md + este arquivo, mas só entram em uso depois de reimportadas no OpenBot.
4. **"Não copie o estilo usado antes" (AGENTS.md, teste do ChatGPT):** vale só para o teste até ~13/12? Ficou como está.
5. **TikTok "20:00, 1 h antes do YouTube" (B7) x Short no YouTube às 23:30 (teste de 21/11):** o TikTok vai para 22:30 ou fica às 20:00?
   Nada foi mudado no TikTok.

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

<!-- PARA_AGENTES: resumo que o estudio.py manda ao Gemini e ao Codex em toda revisão/embalagem (manter curto) -->
REGRAS DO CANAL BRUNTOSTA (League of Legends, o Bruno joga ADC; comentaristas de IA Rita e Gomes; webcam com reação real):
- Português do Brasil, gíria real de LoL: kill, double/triple/quadra/penta kill, first blood, outplay, farm. NUNCA "abate",
  "eliminação", "abatido"; nunca KDA entre parênteses.
- Só fatos reais: nada de kill, multikill, first blood, dano, item, resultado ou fala que não esteja nos FATOS/dados da Riot
  ou no vídeo. Na dúvida, não afirme.
- Títulos com curiosidade, curtos e fiéis; Shorts no YouTube terminam com #Shorts. Convidar, nunca implorar: no máximo uma
  pergunta natural para a comunidade ("rapaziada", "galera", "chat").
- Edição leve: nada que esconda a jogada, o HUD ou a webcam. A webcam gravada no jogo fica como está (não pedir para borrar
  o fundo). As vozes da Rita e do Gomes são identidade do canal (não sugerir tirar).
- Nunca mencionar a empresa onde o Bruno trabalha, a companheira dele nem dívidas.
- Critique com segundos REAIS do vídeo; se não tiver certeza do tempo, não invente.
<!-- FIM_PARA_AGENTES -->
