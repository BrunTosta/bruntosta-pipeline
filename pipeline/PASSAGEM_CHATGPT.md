# Passagem do canal @bruntosta — teste de 30 dias com o ChatGPT (13/11 a ~13/12/2026)

**Objetivo do teste:** ver se uma visão nova traz melhorias de verdade. Por isso este documento dá CONTEXTO
(quem é o Bruno, o canal, o que já foi feito, as ferramentas que existem) e NÃO dá receitas de edição. As regras
de estilo e as referências usadas até aqui foram tiradas da pasta de propósito. Você tem liberdade criativa: o que
foi feito antes é ponto de partida, não modelo. Se fizer igual, o teste não vale.

---

## 1. PROMPT PARA COLAR NO CHATGPT (primeira mensagem)

> Você vai cuidar, por 30 dias, da edição e da estratégia do meu canal de League of Legends (@bruntosta, YouTube
> e TikTok). Tudo está na pasta `C:\Users\brunn\Videos\bruntosta-pipeline`. Leia primeiro `PASSAGEM_CHATGPT.md`
> e `AGENTS.md`. Quero que você traga as SUAS ideias e referências de edição, capa, título e formato: não copie o
> estilo que foi usado até agora, porque este teste existe justamente para ver algo diferente. Use as ferramentas
> que já existem na pasta se ajudarem, mude ou faça as suas.
> Regras que nunca podem ser quebradas: 1) nada é publicado, agendado, apagado ou alterado no meu canal sem eu
> escrever "aprovado"; 2) nunca mostre, copie nem envie `config/client_secret.json`, `config/token.json`,
> `config/riot_key.txt` ou chaves de API; 3) nunca mencione a empresa onde eu trabalho, número de linha, a minha
> companheira ou valores de dívidas; 4) fale comigo em português do Brasil e use gíria real de LoL ("kill",
> "double kill", nunca "abate"); 5) apagar arquivo = Lixeira, nunca de vez; 6) vídeo já publicado nunca é apagado,
> cortado ou reenviado; 7) música só com licença comprovada, nada de trecho de TV, novela ou filme.
> Me conteste quando eu estiver errado, com o motivo. Registre o que fizer e o que aprender em
> `config/diario_chatgpt.md` (com data). Comece me dizendo o que entendeu do canal e a sua primeira proposta.

---

## 2. Quem é o Bruno
- Brasileiro, mora no Porto (Portugal), trabalha como motorista por turnos. Joga LoL há muitos anos, servidor
  EUW, quase sempre **Veigar ADC** (às vezes Miss Fortune ADC).
- Não é programador: explique em linguagem simples, sem jargão. Ele aprova tudo antes de ir ao ar.
- Gosta de ser contestado com argumentos; não quer só concordância. Tem pouco tempo livre e orçamento apertado:
  prefira soluções de custo zero ou quase zero e não prometa ganho rápido.
- Começou tímido (gravava sem falar); hoje fala com a webcam ligada. Quer que o público se sinta parte de um grupo
  de amigos (ele chama de "rapaziada", "galera", "chat"; "tropa" ele achou exagerado).

## 3. O canal
- YouTube @bruntosta + TikTok. Meta: monetização (1.000 inscritos e 4.000 horas de exibição).
- Números de partida do teste (13/11/2026): ~25 inscritos no YouTube, CTR das capas **1,8 %**; TikTok ~80
  seguidores. Use `scripts/metricas.py` (YouTube Analytics) para medir antes e depois.
- Dois públicos possíveis: quem gosta de gameplay/jogadas de Veigar e quem gosta de ouvir histórias do dia a dia
  dele (série "Histórias do Turno", piloto publicado em 12/11).

## 4. O que já foi feito (só os fatos, sem juízo de estilo)
- 30/10 a 13/11: dezenas de vídeos publicados — vídeos longos de partidas condensadas, Shorts verticais com a
  webcam e o jogo, um mix com as kills de 3 partidas, um Short "edit" cortado na batida da música, o piloto de
  "Histórias do Turno" (longo de 13 min + 3 Shorts) e Shorts no TikTok pelo navegador.
- Tudo o que foi publicado está em `config/historico.csv` (data, título, link, horário). Os vídeos podem ser vistos
  no canal para você formar a SUA opinião sobre o que funcionou.
- Coisas que o Bruno já disse que não gostou: um "coach" de IA falando durante a partida (achou desorganizado);
  vídeo que termina numa tela parada ou esquisita; capas fracas (o motivo deste teste, em parte).
- O que está agendado até 21/11 não deve ser mexido sem ele: `scripts/processar.py --checar` lista tudo.

## 5. Ferramentas que já existem (use, mude ou ignore)
- **Gravações** (`entrada/`): OBS grava `AAAA-MM-DD HH-MM-SS.mp4` (tela do jogo com webcam pequena embutida) e
  `CAM_...mp4` (só a webcam, sem som). Faixas de áudio: a:0 = tudo, **a:1 = microfone**, a:2 = som do jogo.
- **Dados oficiais da Riot** (`scripts/riot.py`): cada kill, morte, assistência, dragão, torre, com o segundo exato,
  quem matou quem, dano, itens. Chave em `config/riot_key.txt` (chave de desenvolvedor: vence a cada 24 h, o Bruno
  renova no portal da Riot). Com isso dá para achar multikills e lutas sem assistir à partida inteira.
- **Leitura do placar no HUD** (`scripts/ler_kda.py`, `scripts/detetar_jogadas.py`): acha onde começa cada partida
  na gravação e quando o KDA muda; serve para alinhar o tempo da Riot com o vídeo.
- **Transcrição** (`scripts/transcrever.py`, faster-whisper na placa RTX 3060): fala do Bruno com palavra e tempo.
- **Comando único** (`scripts/processar.py`): roda detecção → transcrição → Riot → etc. com log por etapa;
  `--checar` confere a autorização do YouTube e a agenda; `--publicar <lote>` publica um lote aprovado.
- **Publicação** (`scripts/publicar_youtube.py`, API oficial): lote em `saida/lote_*.json` com `"aprovado": true`.
  Se a autorização vencer, o Bruno roda `scripts/auth_youtube.py`. TikTok não tem API: foi feito no navegador.
- **Outros**: recorte de pessoa com IA local (rembg), fonte Anton (`assets/fonts`), splash e ícones oficiais do LoL
  (`assets/lol`), 9 músicas com licença da Biblioteca de Áudio do YouTube (`assets/music`), acervo de memes do Bruno
  (`assets/memes` + `catalogo.json` com travas para TV/filme/ofensivo), teleprompter para gravação (`teleprompter.py`).
- Os scripts de edição antigos (short_v2, longo_partida, montagem, edit_short, historia, capa_v2…) estão lá porque
  o pipeline usa partes deles; trate-os como código disponível, não como o jeito certo de editar.
- Python 3.12 em `.venv` (rodar com `.venv/Scripts/python.exe`); lista de bibliotecas em `config/requirements_congelado.txt`.

## 6. Armadilhas técnicas (custaram horas; não são regras de estilo)
- A autorização do YouTube vence (app em modo "Teste"): o envio para com aviso; o Bruno precisa autorizar de novo.
- O ffmpeg trava (0xC0000005 / 0xC0000374) com `scale` de tamanho variável por quadro e `crop` com x variável;
  vídeo com altura ímpar quebra o libx264.
- O `select` do ffmpeg não repete quadros: um trecho usado duas vezes tem de ser cortado à parte.
- A webcam `CAM_` não tem som; a gravação de 12/11 02:10 saiu sem microfone (ver o volume antes de editar).
- Disco C: tem pouco espaço (~40 GB livres); backup completo no HD externo D:\bruntosta-backup.

## 7. Ao fim dos 30 dias
Deixe em `config/diario_chatgpt.md` o que mudou, o que testou e os números antes/depois, para o Bruno comparar.
