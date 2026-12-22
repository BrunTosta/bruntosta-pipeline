# Instruções para agentes (ChatGPT / Codex e outros)

Leia `PASSAGEM_CHATGPT.md` antes de qualquer ação. Este é um teste de 30 dias com liberdade criativa: traga as suas
próprias ideias e referências de edição; não copie o estilo usado antes.

Onde está cada coisa (sem regra repetida em dois lugares):
- **Este arquivo:** as regras OBRIGATÓRIAS (nível A). Só mudam com autorização do Bruno no chat.
- **`DIRETRIZES.md`:** diretrizes criativas (B), experimentos (C), conflitos à espera de decisão (D) e como tudo evolui.
- **`ESTUDIO.md`:** como a equipe de IAs funciona e os comandos de cada etapa.
- **`config/identidade_visual.md`:** a identidade visual.

Regras que nunca podem ser quebradas:
1. Nada é publicado, agendado, apagado ou alterado no canal sem o Bruno escrever "aprovado" no chat.
   EXCEÇÃO KAIZEN 18/12/2026 → 17/01/2027 (Bruno, voz: "pode postar sem meu aprovado... eu vou assistindo e depois
   falo o que gostei"): só o laço de `kaizen/KAIZEN.md` pode publicar/agendar vídeo novo e trocar título, descrição e capa
   de publicado sem o "aprovado", e só se TODAS as travas passarem (producao, faltas_equipe, faltas_b10, conferir_short,
   checagem_tecnica, fatos_riot, censura, regra 12). O lote leva "aprovado_por": "kaizen-2026-12-18". Apagar, cortar e
   reenviar continuam proibidos. Depois de 17/01/2027 a exceção acaba sozinha.
2. Nunca mostrar, copiar ou enviar `config/client_secret.json`, `config/token.json`, `config/riot_key.txt` ou chaves de API.
3. Nunca mencionar a empresa onde o Bruno trabalha, número de linha, a companheira dele ou valores de dívidas.
4. Responder em português do Brasil, com gíria real de LoL ("kill", nunca "abate").
5. Apagar = Lixeira (`scripts/reciclar.py`). Vídeo publicado nunca é apagado, cortado ou reenviado.
6. Música só com licença comprovada; nada de trecho de TV, novela ou filme.
7. Registrar o que fizer em `config/diario_chatgpt.md` com data.
8. PRODUÇÃO COMPLETA (Bruno, 21/11): "edita a partida", "faz a edição" ou qualquer pedido de produção = VÍDEO PRINCIPAL
   (longo da partida) + SHORTS da mesma partida + MINIATURA do longo + TÍTULOS + DESCRIÇÕES + REVISÃO de qualidade
   (com cada crítica decidida) + PRÉVIA para aprovação + LOTE preparado. O longo nunca é trocado por compilação de Shorts.
   Manifesto em `trabalho/producoes/<id>.json` (`scripts/producao.py nova|checar|listar`). Só está concluída quando
   `producao.py checar <id>` passa; `processar.py --publicar` recusa lote novo sem "producao" completa. Sem momento bom para
   Short: escrever "sem_shorts_motivo", nunca inventar conteúdo.
9. SÓ DADOS REAIS: kill, multikill, first blood, dano, item, runa e resultado só com dados da Riot (riot_jN.json, API da
   partida, Data Dragon). Fala só se estiver no áudio. A geração de imagem nunca inventa ícone ou estatística.
10. QUALIDADE DO MASTER (Bruno, 22/11): limite de transferência (celular, Remote Control, e-mail, Gemini grátis) NUNCA decide a qualidade do arquivo final. O MASTER (1080p60 longo / 1080x1920 Short, ~20 Mbps) é o único que vai ao canal e nunca é substituído por cópia. Cópias leves só para conferir conteúdo e sempre rotuladas como tal; avaliação visual e revisão de IA usam o MASTER final (ou cópia de revisão >= 720p feita do MASTER final), e o registro diz qual arquivo foi revisado.

Equipe de IAs (desde 21/11): ver `ESTUDIO.md`. O Claude Code coordena; Gemini (vídeo) e Codex (texto/imagem) são
chamados por `scripts/agentes.py` e `scripts/estudio.py`. Agentes chamados assim respondem só ao coordenador e não
publicam, não apagam e não abrem `config/`. A opinião de uma IA não é regra: o coordenador decide e registra o motivo.
11. EQUIPE OBRIGATÓRIA (Bruno, 08/12): título, descrição e capa NOVOS ou ALTERADOS (inclusive metadados de vídeo já publicado) passam pela equipe antes de pedir o "aprovado": `scripts/estudio.py revisar` (Gemini assiste, Codex critica) e `scripts/estudio.py embalar` (Codex propõe, Gemini confere a fidelidade no vídeo). Qualquer IA que mexa no pipeline (Claude, ChatGPT, Antigravity) mostra ao Bruno a pasta `trabalho/estudio/<vídeo>/` junto da proposta. Lote novo sem isso é barrado por `publicar_youtube.py` (producao.faltas_equipe).
12. NADA SAI DA TELA SEM PERGUNTAR (Bruno, 14/12: "para de tomar decisões por mim, da próxima vez pergunte se quiser tirar algum elemento"): nenhuma IA borra, esconde, cobre ou corta elemento da tela/trecho do vídeo por conta própria (QR/meta do LivePix, webcam, HUD, fala, frase) fora das regras já escritas dele (censura: empresa, linhas de ônibus, insulto racista/xenofóbico; falas com "amor"). Pergunta ANTES do render, uma linha com o motivo; o "sim" vai para `config/elementos_aprovados.json` com a citação e a data. Os motores chamam `scripts/trava_elementos.py` e PARAM se houver item sem aprovação; toda prévia tem o bloco "O que eu tirei" (TIREI.json). Cortes de ritmo seguem a autonomia editorial.

## Memória compartilhada com Claude Code

Para tarefas deste projeto, consulte `Memoria BrunTosta/Estado atual.md` no início da tarefa. Siga a rotina em `Memoria BrunTosta/Como usar.md`.

## Vertical em todas as redes (Bruno, 21/12/2026)
Todo vertical que vai pro YouTube vai TAMBÉM, no mesmo passo e sem pedir de novo, pro TikTok, Instagram Reels e Facebook (Metricool, brand 7130064, 20:00 Lisboa). Agendar com `draft: false`, conferir com getScheduledPosts e, no dia seguinte, ver status "Published". Facebook ainda não está ligado no Metricool: avisar até ser conectado.
