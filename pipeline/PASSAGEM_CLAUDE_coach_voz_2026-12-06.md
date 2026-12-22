# Passagem para o Claude — coach de voz BrunTosta

Projeto local: `C:\Users\brunn\Videos\bruntosta-pipeline`

**Objetivo:** ficar só com a Rita, usar a cota gratuita do Gemini e fazer a Rita comentar como uma jogada aconteceu, olhando a sequência de quadros da gravação. Começar pelas gravações locais, sem overlay na tela do Bruno.

## Prioridade agora: Rita comentando a jogada pelos quadros

A API local do LoL (porta 2999) já fornece ChampionKill, Multikill, FirstBlood e Ace. O coach sabe quem matou, quem morreu e em que segundo da partida, e também lê a vida atual do Bruno. Os eventos da Riot servem para localizar o trecho. A imagem é o que permite à Rita explicar a execução.

- **Kill ou morte do Bruno:** selecionar quadros de alguns segundos antes e depois. Uma kill isolada já serve. Se houver várias kills na mesma luta, agrupar o lance para não repetir comentário.
- **Detalhe real da luta:** a Rita deve tentar identificar algo que aconteceu de verdade. Exemplos: entrou debaixo da torre e saiu vivo; errou uma habilidade e ainda finalizou; morreu mas levou outro campeão junto. Flash na parede é só um exemplo, não uma categoria fixa. Ela só diz que foi Flash se a imagem mostrar isso.
- **Lance sem kill nem morte:** permitir escolher o timestamp manualmente. Caso típico: uma tentativa frustrada em que o Teemo some no mato. Ler o minimapa para revisar ganks fica para depois. O foco agora é a sequência visual da luta inteira.
- **Reação durante a partida (se for adaptar):** reutilizar a fonte "Jogo lol" do OBS e guardar uma janela curta de quadros em RAM. O comentário precisa chegar enquanto ainda faz sentido. Meta de teste: até 3 s da kill até a primeira palavra; se passar disso, descartar. A revisão de gravação não depende desse prazo.

## O que já foi confirmado

| Verificação | Resultado |
|---|---|
| Teste com gravação local | Em `entrada/2026-12-05 15-54-11.mp4`, perto de 02:35, dá para ver o Veigar com pouca vida perto da parede, matando o Varus e morrendo logo depois. O FFmpeg extraiu 16 quadros de 8 segundos em 0,68 s, sem chamar API. Foi só um teste de extração local do MP4. |
| Tempo da reação que já existia | Nesse lance, o coach enviou o evento ao Gomes às 15:56:47.125 e registrou o começo da fala às 15:56:48.115: 0,99 s do envio do evento até o começo da fala, usando só o texto da Riot. Esse tempo não inclui visão. |
| Captura pelo OBS | `chat_obs.py` já pede um quadro da fonte "Jogo lol" pelo WebSocket, cerca de uma vez por segundo durante a partida. Recebe um PNG de 1920 px de largura, recorta o chat e compara o recorte no PC. Se a mudança for suficiente, consulta o Gemini 3.1 Flash-Lite, com pelo menos 2 s entre consultas. Usa a mesma chave do coach, em chamadas separadas da voz. Não precisa deixar a prévia do OBS aberta. |
| Medição existente | O coach já grava os eventos `rita_comecou` e `gomes_comecou`, que dá para aproveitar. Ainda falta medir, com visão, o tempo da kill até a primeira palavra da Rita, e o impacto em CPU, GPU, RAM, FPS e OBS. |

Exemplo do comentário que esse teste permitiria: «Caramba, Bruno, você tava por um fio e ainda levou o Varus junto!».

A seleção automática e a análise pela Rita ainda não foram implementadas. Nenhum arquivo do coach foi alterado.

## Voz, cota e cobrança

- **Só a Rita:** o Gomes sai. Já existe `Iniciar Rita sozinha.bat`. A Rita usa o Gemini 3.8 Live com a voz Kore, e o Gemini 3.1 Flash Live Preview fica de reserva. Os dois modelos têm cota gratuita em projetos elegíveis e a mesma tarifa publicada para áudio no plano pago.
- **Portão do microfone:** hoje o portão manda silêncio em vez de parar o envio. Ele costuma ficar aberto por 0,7 s depois de detectar sinal; quando fecha, troca os blocos por zeros e continua transmitindo. A testar:
  - detecção local de fala, com uma pequena margem para não perder a primeira sílaba;
  - sinal de fim de fala, e envio pausado até o Bruno falar de novo;
  - medir segundos de áudio enviado, tempo de sessão e latência;
  - parar as reconexões quando houver erro de saldo.
- **Chave e projeto:** a chave atual pertence a um projeto com faturamento. Para usar só a cota gratuita, configurar a Rita com a chave de um projeto gratuito elegível, sem faturamento vinculado. O limite exato do projeto gratuito ainda precisa ser confirmado no AI Studio. Não abrir chamadas que possam gerar cobrança durante o teste. (Preços do Gemini Live · Limites do projeto)
- **Diagnóstico de 05/12/2026:**
  - A primeira falha de saldo encontrada foi às 16h27: erro 402, créditos pré-pagos esgotados. A Rita e o Gomes tinham conectado por volta das 15h47.
  - As últimas chamadas editoriais bem-sucedidas daquele dia foram até 13h13. O log editorial mostra 620 mil tokens em 19 chamadas. Isso mede uso, não prova quanto foi cobrado.
  - Os 413 erros de queda das sessões de voz aconteceram durante as reconexões depois do bloqueio. Sozinhos, não explicam o débito.
  - Ainda não foram verificados o horário exato da recarga de R$ 30 e a origem dos −R$ 148. Se for mesmo saldo pré-pago negativo, o Google diz que ele será descontado da próxima compra de créditos. Só o histórico de Transações confirma se houve débito no cartão. (Regra do Google para saldo negativo)

## Claude para build e composição

O coach já tinha uma consulta ao Claude para perguntas como "qual item comprar" e "como jogar essa composição", com os dados da partida. Esse caminho usava a API da Anthropic, cobrada à parte, e os logs não dão uma média confiável de latência.

A opção a avaliar é o Claude Code autenticado na assinatura do Bruno, via `claude -p`, dentro da cota do plano:
- Mantendo a voz atual da Rita, o Gemini Live continua cuidando do áudio.
- Uma voz local em português dispensa a API de voz, mas muda a sonoridade e pode deixar mais pausa entre turnos.
- Havia Claude Desktop na máquina, mas o comando `claude` não estava disponível no terminal.
- Nenhum teste de latência pelo plano foi feito. (Claude Code pela assinatura)

## Próximo passo

1. Ler primeiro `PASSAGEM_CHATGPT.md` e `AGENTS.md`, na pasta do projeto.
2. Preparar um teste de revisão sobre gravações locais: pegar o timestamp de um evento da Riot, ou um timestamp manual, e extrair os quadros antes e depois.
3. Reproduzir o caso Veigar × Varus e validar em outras jogadas gravadas.
4. **O teste passa quando** o trecho certo é selecionado e o comentário cita um detalhe que dá para conferir nas imagens.
5. Registrar separadamente o tempo de extração, o de análise e, quando a voz for testada, o tempo até a primeira palavra.

Arquivos para conferir:
- `partida.py`: leitura da Riot e interpretação de kills e multikills.
- `chat_obs.py`: captura da fonte do OBS, filtro local e consulta de imagem.
- `coach_live.py`: microfone, Gemini Live, consulta de build ao Claude e contadores de fala.
- `trabalho/coach_lol/eventos/eventos_20261205_154751.jsonl`: evidência do lance, tempos de fala e erros de saldo.
- `relatorios/agentes_log.jsonl`: uso editorial registrado pelo Gemini.

Usar os arquivos como fonte e manter o teste em gravações locais: sem overlay, sem publicar e sem expor chaves. Se a análise depender de uma API, confirmar antes que a chamada vai usar um projeto gratuito.

---

## Atualização (06/12): nova chave do Gemini

O Bruno revogou todas as chaves antigas do Gemini e criou uma nova. **Considerar inválida qualquer chave que já estava configurada no PC.**

- **Antes de testar a Rita:** passar ao Bruno o comando exato para definir a nova `GEMINI_API_KEY` no Windows, de forma que o atalho "Iniciar Rita sozinha" use a chave nova. O próprio Bruno digita o valor localmente. **Nunca pedir para colar a chave no chat, nem mostrá-la em logs.**
- **Depois de atualizar:** abrir uma nova sessão do terminal ou reiniciar o coach, para ele carregar o valor novo.
- **Cota:** criar a chave nova não garante cota gratuita. Antes de qualquer chamada de teste, confirmar com o Bruno se ela pertence a um projeto gratuito elegível, sem faturamento vinculado.
- **Leitor de chat do OBS:** ele também usa a `GEMINI_API_KEY` (o coach passa a mesma chave para o `chat_obs.py`), então também é afetado pela troca.

Situação conferida em 06/12, só verificando se a variável existe, sem ler o valor:
- A `GEMINI_API_KEY` existe como variável de **usuário** do Windows. Não existe no nível de máquina.
- Não existe `GOOGLE_API_KEY`.
- `Iniciar Rita sozinha.bat` não define a chave; ela vem do Windows.
- O coach lê primeiro o ambiente do processo e, se não achar, o registro `HKCU\Environment`.
- Também usam essa chave: `coach_cs.py` e `scripts/agentes.py`.

Comando para o Bruno rodar no PowerShell. Ele pede a chave sem mostrá-la na tela e não deixa a chave no histórico:

```powershell
$s = Read-Host "Cole a nova GEMINI_API_KEY" -AsSecureString; $b = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s); [Environment]::SetEnvironmentVariable("GEMINI_API_KEY", [Runtime.InteropServices.Marshal]::PtrToStringBSTR($b), "User"); [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b); Remove-Variable s, b; "GEMINI_API_KEY atualizada"
```

Depois de rodar: fechar o coach (atalho "desligar") e qualquer terminal aberto, e só então abrir "Iniciar Rita sozinha". Um processo que já estava aberto continua com a chave antiga até ser reiniciado.

## Resultado do 1.º teste (06/12): `scripts/revisao_lance.py`

O script pega as kills e mortes registradas no coach, converte cada uma para o segundo da gravação (hora do evento menos a hora de início que está no nome do arquivo) e junta kills a menos de 10 s uma da outra no mesmo lance. Depois extrai 16 quadros, de 6 s antes até 3 s depois, e faz uma consulta de imagem ao Gemini. O resultado fica em `trabalho/revisao_lance/<video>_<seg>/`: quadros, `folha.jpg` com todos eles e `resultado.json` com os tempos.

- Na gravação `2026-12-05 15-54-11.mp4` o script achou **20 lances**.
- Extração: 0,7 a 0,9 s por lance.
- Análise: Flash-Lite em 4 a 10 s; `gemini-flash-latest` em 72 a 84 s (estava sobrecarregado, com 503 em alguns lances). Cerca de 18 mil tokens de entrada por lance.

Conferência humana, olhando a folha de quadros de cada lance:

| Lance | Detalhe dito pela IA | Conferido? |
|---|---|---|
| nº 1, 02:30: kill no Varus e morte para a MF | Flash-Lite: "E prendendo o Varus" (q3–5). Flash: "barra de conjuração da ult" (q9) | A jaula do E aparece. A "barra da ult" é duvidosa, porque a ult do Veigar não tem barra de conjuração. A finalização com Q não dá para ver. **Parcial.** |
| nº 4, 08:31: kill na MF | Cárcere do E prendendo a MF e finalização com W (q8–10) | Os pilares verdes do E aparecem em volta dela, e o W cai do alto no q11. **Passa.** |
| nº 20, 70:57: double kill | Jaula do E no corredor (q6–13) | Os pilares do E aparecem. A IA disse **"Fiddlesticks e Tahm Kench"**, mas o fato da Riot não traz os nomes: **inventou ou leu na tela sem confirmação.** |

**Lições:**
- Passar à IA os nomes das vítimas de cada kill, para ela não adivinhar.
- O Flash-Lite descreve, mas inventa a finalização. Proibir "finalizou com X" quando não houver efeito visível.
- O Flash-Lite escreveu "abate" na descrição, mas não no comentário. Reforçar a regra.

**Pendente:**
- Aumentar a janela "antes" para lutas que começam mais cedo.
- Recortar a webcam dos quadros antes de mandar para a API (no plano grátis o Google pode usar os dados).
- A voz ainda não foi testada.

---

## ESTADO NO FIM DE 06/12 (ler isto primeiro na próxima sessão)

Nada disto foi testado numa partida ou call real ainda. O próximo passo é o Bruno jogar uma partida e o Claude ler o log:
`scripts/ver_conversa.py` + eventos `tokens`, `trava_limite`, `mic_uso`, `nome`, `lance_tela`, `quem_chamou`, `clipe`.

### Dois atalhos (só a Rita; o Gomes está fora)
- **"Iniciar Rita sozinha.bat"**: microfone do PC, com a janela.
  - Liga as variáveis CHAT=0, LANCES_TELA=1 e PELO_NOME=1.
- **"Rita no Discord - ligar/desligar"** (Área de Trabalho → `scripts/rita_discord.py`): sem janela.
  - O bot SEGUE o Bruno para a call dele, só nos servidores liberados (lista `"servidores"` no `~/.bruntosta/discord.json`; sem a lista, só o BrunTosta).
  - A Rita sabe quem a chamou: a ponte avisa pela porta UDP 47996.
  - Sugerido ao Bruno: desligar "Public Bot" no Developer Portal.

### O que mudou no coach (coach_live.py e módulos novos)
1. **Prompt enxuto** (`rita_prompt.py`, 8,7 mil caracteres contra 33 mil).
   - Tem tudo: chat do YouTube, build, inglês, assuntos, seleção, lances.
   - A Rita é a AMIGA e também a EDITORA.
   - `COACH_LIVE_ENXUTO=0` volta ao prompt antigo.
2. **Sem tema proibido** (decisão do Bruno): família, filho, finanças, trabalho. A regra do AGENTS.md vale só para os textos publicados.
3. **Memória de amizade** (`rita_amizade.py` → `trabalho/coach_lol/rita_amizade.json`).
   - Atualiza ao abrir o coach, com a conversa anterior: 1 consulta Flash-Lite grátis.
   - Só senha e chave ficam fora.
4. **Microfone só quando ele fala** (`COACH_LIVE_MIC_SO_FALA`): 0,4 s antes e 1,2 s de cauda.
5. **Botão = o nome** (`nome_rita.py`).
   - Whisper small na RTX 3060: ~0,2 s por checagem e ~460 MB de memória de vídeo. As DLLs da NVIDIA vêm dos pacotes `nvidia-*` do venv.
   - Usa `hotwords="Rita"` (o `initial_prompt` inventava o nome).
   - Checa aos 1,8 s de fala e depois a cada 0,8 s; no fim, checa a fala inteira.
   - Fala sem "Rita/Rito/Gomes" não sai do PC. Falar por cima dela sem o nome não corta a Rita.
6. **Lances vistos** (`olho_lance.py`).
   - Quadros da fonte "Jogo lol" pelo obs-websocket, 4 por segundo, guardados em RAM.
   - Ult, D e F pelo "relógio azul" de recarga no HUD, calibrado em 1920x1080. Kill e morte vêm da Riot.
   - Cada lance manda 2 quadros de 768 px + o recorte do chat do jogo.
   - O lance sai ~1 s depois da jogada; a 1.ª palavra dela sai em ~1 s.
7. **Limite do plano grátis (3.8 Live = 65 mil tokens por minuto; sem limite diário na tela de cotas)**:
   - histórico curto: `COACH_LIVE_CONTEXTO` 14 mil → 8 mil;
   - trava `cabe_fala_auto`: fala automática só abaixo de 55% do limite; a voz do Bruno nunca é bloqueada;
   - cada fala custou 3,5 a 5 mil tokens no teste.
8. **Editora**: a ferramenta `clipar` grava em `trabalho/coach_lol/clipes.jsonl` (hora, últimos 30 s, ideia de edição). LER isso antes de editar a partida.
9. **Leitor do chat do LoL desligado** (o chat do jogo agora vem no recorte da imagem do lance).

### Pendências
- **Teste real:** uma partida (PC) e uma call (Discord). Ajustar com o log:
  - acertos e erros do nome com o barulho do jogo;
  - FPS enquanto ele fala;
  - atraso real dos lances;
  - minutos em que a trava agiu.
- **Reconexão:** em 05/12 o coach tentou reconectar 372 vezes depois que o saldo acabou. Fazer parar e avisar na 1.ª recusa de cota/saldo. Foi oferecido e ainda não foi feito.
- **Recalibrar `ICONES`** no `olho_lance.py` se a escala do HUD mudar.
- **Comando `/rita entrar|sair`** no Discord: citado, não feito (ela segue o Bruno automaticamente).
- **Explicado ao Bruno:**
  - no plano grátis o Google pode usar as conversas;
  - avisar os amigos na call.
- **Correção sobre a cota de 05/12 às 14:22:** o erro foi genérico. A causa mais provável são os 4 reinícios em 2 min, com Rita e Gomes de prompt grande. NÃO foi o acúmulo da madrugada (eu tinha dito isso errado), nem o bot do Discord em si.

### Backups (raiz do pipeline)
- `coach_live_antes_{rita_amiga,aberta,trava_limite,pelo_nome,discord_solo}_2026-12-06.py.bak`
- `rita_amizade_antes_aberta_*.bak`
- `discord_ponte_antes_seguir_*.bak`
- `Iniciar Rita sozinha_antes_2026-12-06.bat.bak`

## 10/12: picote da voz da Rita (corrigido, falta confirmar em partida)
- **Causa:** desde 08/12 (`SEM_CORTE`) a fala do Bruno não corta a Rita no Google, mas o coach seguia soltando cada pedaço do áudio dela só com 0,6 s sem voz no mic (`bruno_falando`). Quando ele falava no meio da resposta, a voz dela parava e voltava em rajadas.
- **Medição** (`scripts/medir_picote.py --real --vezes 3`, sem partida e sem tocar som): o Gemini manda a voz 3,9 a 6,7x mais rápido que o tempo real, então a rede não é a causa. A saída de som (24 kHz, bloco 50 ms, latência 0,2 s) ficou sem atraso em 30 s. Simulando o Bruno falando 2 s no meio da resposta: portão antigo = buracos de 3,4 s e 1,7 s; portão novo = 0.
- **Correção** (`coach_live.py`; backup `coach_live_antes_picote_2026-12-10.py.bak`): depois que a fala dela começa, o resto sai direto. Ela continua sem COMEÇAR por cima dele. Para voltar ao jeito antigo: `COACH_LIVE_PAUSA_SE_FALAR=1`.
- **Medidor novo:** evento `saida_buracos` (n, segundos) e o aviso "Voz da Rita/Gomes picotou Nx" na janela. O antigo `saida_engasgos` só via falha da placa e ficou em 0 desde 01/12.
- **A captura "Rito Gomes" do OBS** está em prioridade "mesmo executável" (python.exe), então pega qualquer python que toque som. Não causa o picote. Teste com som só com o OBS parado.

## 12/12: a Rita escuta o voice do time no LoL (parte 1 feita; falta testar numa partida)
- **Pedido do Bruno:** ela dublar o que o time fala pra ele não ficar perdido, com um filtro (só gente, só o que importa). Parte 2 (ela falar no voice pelo Voicemeeter) ainda NÃO foi feita.
- **Peças:**
  - `recursos/captura_processo/captura_processo.exe` (fonte `.cs` ao lado, compilado com o csc do .NET do Windows): som de UM programa por process loopback, 16 kHz mono no stdout.
  - `escuta_time.py`: escuta "League of Legends" e "RiotClientServices" ao mesmo tempo (ainda não se sabe qual dos dois toca o voice; o log `time_ouvido` diz em `fonte`).
  - Em cada fonte: detector de voz Silero (vem no faster-whisper), checagem a cada 1 s, pausa de 0,6 s = outra fala.
  - Língua escolhida só entre en/pt/es (`COACH_LIVE_ESCUTA_LINGUAS`), transcrita pelo mesmo Whisper small do nome.
  - Filtros: narrador do jogo, alucinação e ruído. Classes: urgente / xingamento / papo.
- **No coach** (`COACH_LIVE_ESCUTA_TIME=1` por padrão; backup `coach_live_antes_escuta_time_2026-12-12.py.bak`):
  - urgente em outra língua: ela fala na hora, numa frase curta ("O time pediu Barão"), esperando até 6 s ninguém estar falando; recado com mais de 10 s é jogado fora;
  - urgente em português: só com `COACH_LIVE_ESCUTA_TIME_PT=1` (ele já ouviu);
  - papo em outra língua: resumo a cada ~45 s, fora de luta (ela fica calada se não houver nada útil);
  - papo em português: só contexto (ela usa se ele perguntar "o que o time falou?");
  - xingamento: 1 aviso discreto depois de 3.
- **Teste sem partida:** 6 falas com voz natural e ruído de jogo, tocadas num processo à parte e capturadas pelo .exe.
  - As 6 saíram certas: narrador descartado, 3 urgentes (inglês e espanhol), 1 papo, 1 xingamento.
  - Atraso de ~1–2 s depois do fim da fala; Whisper ~0,2 s por fala.
  - Com a voz robótica do Windows a língua e o texto saem errados até no large-v3 (teste ruim, não usar).
  - Teste automático: `tests/test_escuta_time.py`.
- **Próxima partida, ler no log:**
  - `time_ouvido`: fonte, texto, classe;
  - `time_passado` e `time_resumo`;
  - se o narrador ou a voz da própria Rita aparecerem como "time".
- **Voicemeeter v1130 baixado** (site oficial, assinatura válida da VB-Audio) em `recursos/instaladores/voicemeeter_v1130/extraido/voicemeetersetup.exe`.
  - NÃO instalado: pede administrador e reinício; o Bruno instala fora de live.
  - É para a parte 2.
