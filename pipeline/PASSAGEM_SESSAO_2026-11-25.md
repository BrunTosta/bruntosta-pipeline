# Passagem de sessão: 25/11/2026 (Claude Code)

Leia isto primeiro. Regras obrigatórias continuam em `AGENTS.md`. O diário completo está em `config/diario_chatgpt.md`.

## Estado agora
- **Última live montada (24/11):** transmissão `VqJfEOZBAyQ`, "Fim de turno: LoL com 2 IAs 🎧" (aprovada pelo Bruno). Os arquivos estão em `saida/live_2026-11-24/`:
  - capa (Codex);
  - abertura de 29 s com 4 falas da Rita e do Gomes;
  - `aplicar_live.py`.
  No OBS foi criada a cena **"Fim de Turno"**: toca a abertura uma vez, depois trocar para "Lol Horizontal". O código do coach não foi alterado.
- **Novo formato "Fim de Turno"** (ideia aprovada na prática):
  - a Rita e o Gomes recebem o Bruno depois do trabalho;
  - o chat vota a "bateria de 1 a 100";
  - o Bruno conta o dia enquanto a fila carrega, o que serve de piloto das **Histórias do Turno**;
  - nada de prometer horário fixo.

## Vídeo de apresentação do canal (em andamento, NADA publicado)
- **Fontes:**
  - `entrada/celular_2026-11-23_121618.mp4` (v1, gorro, 10:36);
  - `entrada/celular_2026-11-23_124801.mp4` (v2, tripé, HDR HLG, 6:49).
- **V1 completa (7:43):** `saida/apresentacao_2026-11-23/apresentacao_bruntosta_v1.mp4`. O Bruno achou "amadora / slides". Narrativa e cortes de fala estão em `trabalho/apresentacao_2026-11-23/edl.py` (montar_audio, mixar, renderizar), e a fluidez da narração foi preservada como boa.
- **Demos rejeitadas:**
  - demo 2 (cenários ilustrados substituindo o quarto: "chroma key constrangedor");
  - demo 3 (quarto real + motion graphics, ainda "slide").
  Estão em `trabalho/apresentacao_2026-11-23/v2_demo/`. NÃO reaproveitar efeitos dessas demos.
- **Novo método pedido pelo Bruno:** primeiro referências REAIS do YouTube vistas de verdade (máximo 3), depois uma demo curta. Ele aprovou a **referência 1: Kallaway, "How To Become A Master Storyteller"** (t5Z-Q1bg1tU):
  - imagem de apoio em tela cheia com UMA palavra no tempo da fala;
  - trecho real em quadro inserido com o nome digitado em cima da pessoa.
- **Demo Kallaway (trecho Rita e Gomes, 20 s):**
  - v1: `saida/apresentacao_2026-11-23/demo_kallaway_20s.mp4`;
  - v2: `saida/apresentacao_2026-11-23/demo_kallaway_v2_20s.mp4`, com projeto em `trabalho/apresentacao_2026-11-23/demo_k2/`.
  - Também estão no Drive privado, pasta `bruntosta-previas/apresentacao_2026-11-23`.
  - **A avaliação do Bruno sobre a v2 está PENDENTE.**
- **Regra do Bruno:** nenhum estilo vira padrão sem ele dizer que gostou. Não refazer os 7:43 antes de aprovar a demo. Consumo de tokens enxuto, sem auditorias longas.
- **Privacidade:**
  - a companheira não aparece (nome, imagem, espaço dela);
  - sem vista da janela;
  - sem empresa nem linha.

## Ferramentas novas
- **watch-skill 1.4.3** (MIT) + **yt-dlp**, isolados em `recursos/watch-skill-venv`. Antes de rodar, pôr `recursos/watch-skill-venv/Scripts` no PATH.
  - Não rodar `setup` nem `doctor`.
  - Para julgar ritmo: extrair 2 quadros por segundo com o ffmpeg e montar uma folha.
- **Gemini grátis:** muitas vezes dá 503/429. A revisão crítica pode ser feita pelo Codex com imagens.
- **HyperFrames 0.9.9 + GSAP:** funciona. NUNCA usar `data-motion-blur="on"` (desenha objetos por cima das camadas).

## Pendências
1. O Bruno avaliar a demo Kallaway v2. Se aprovar, aplicar a linguagem ao vídeo completo.
2. Achado: o longo agendado "Briguei com a IA…" tem a legenda gravada errada "AH, FUDGE BLOOD É NOSSO" (era FIRST BLOOD), por volta de 6:12. Não foi mexido.
3. A revisão do Gemini da V1 completa não rodou (503).
4. Confirmar que as músicas do Suno usadas (The Long Way Home, Static Hearts, After the Fall, Built From Nothing) foram feitas com o Pro ativo.
5. Gravações brutas das lives: guardar para reeditar (hoje só sobra a versão com legendas gravadas).
6. Pendências antigas: ver o fim de `config/diario_chatgpt.md` e `config/tarefas_bruno.md`.
