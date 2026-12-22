# Passagem de sessão: 27/11/2026 (Claude Code)

Leia isto primeiro. As regras obrigatórias estão em `AGENTS.md`. O diário completo está no fim de `config/diario_chatgpt.md`. Substitui o `PASSAGEM_SESSAO_2026-11-25.md`.

## PEDIDO DO BRUNO PARA COMEÇAR (27/11): ainda não iniciado
Produção completa (regra 8 do AGENTS.md) das **2 melhores partidas** da gravação `entrada/2026-11-24 23-47-36.mp4`, a live "Fim de Turno" de 1h47 com 3 partidas. Projeto: `trabalho/2026-11-24_23-47-36/`, já processado: riot_j1..3, riot_extra, transcricao_medium, ritmo_j1..3 e o roteiro em `trabalho/dia_2026-11-24/roteiro.txt`.
- **Partida 2:** Veigar bot, 6/4/8, vitória, 27:05, 19.024 de dano (4º da partida). Gancho real: o chat desafiou e o Bruno diz "o chat me desafiou… carregando".
- **Partida 3:** Veigar bot, 11/7/9, vitória, double kill, 25.994 de dano. O time chegou a estar 4.340 de ouro atrás aos 15 min e terminou 4.931 na frente. Luta final com o "amassei todo mundo".
- **Partida 1:** Miss Fortune, 8/8/11, derrota. Fica de fora.

**O que entregar:**
1. **2 longos**, um por partida. Cada partida é um longo; nada de compilado no longo.
2. **2 ou 3 Shorts**, só se houver jogadas boas.
3. **Miniaturas** no estilo de capa aprovado (ver abaixo).
4. **Títulos e descrições.**
5. **Revisão e prévia.** Mostrar antes de publicar; nada é publicado sem "aprovado".

**Ideia para depois (o Bruno disse "depois a gente vê"):** um longo de 5 a 6 min misturando as melhores jogadas de várias partidas, com a Rita explicando por que cada lance deu certo ou errado. Não fazer agora.

## Decisões e estilo aprovados nesta sessão (26/11)
- **Ritmo dos longos:** pipeline `longo_dia_19-11.py` com LONGO_CFG, `legenda: "D"`, `riot_atraso_s: 3`. Fala sempre a 100% e inteira; time-lapse de 300–500% só no silêncio (o Bruno pediu "use o time-lapse"). Corte editorial com `corte_editorial.py`. Modelo de configuração: `trabalho/amostras_2026-11-24/cfg_*.json`.
- **Cartões: entram SÓ 2.** O Bruno disse: "não coloque os 4". São HyperFrames + GSAP, clean, animados e com som. Ficam em `trabalho/amostras_2026-11-24/cartoes_animados/`.
  - **RUNAS no começo** (`cartoes_novos.py runas`): usa a arte semi-realista própria do campeão (`imagens/capa_veigar_2026-11-26/veigar_realista_v1.png`, aprovada "muito bom").
  - **FIM DE PARTIDA no final** (`cartoes_novos.py fim`): VITÓRIA/DERROTA, KDA, dano + posição, ouro, farm/min, participação em kills e build final na ordem de compra.
  - **Ficam de fora:** DANO e BUILD FINAL (`gerar.py`). Estão guardados, mas não entram.
  - **Como renderizar:** `trabalho/reel_demo_2026-11-26/motor/node_modules/.bin/hyperframes render -q high --fps 60`.
  - **Som:** `sons.py` gera os efeitos sintetizados. Misturar a trilha da YouTube Audio Library a ~0,32 e os efeitos ×2,2 (fica em ~−16 LUFS; sem trilha os cartões ficam baixos demais).
- **Capa (o Bruno disse "adorei mesmo"):** pintura digital semi-realista de cinema. Rosto real do Bruno grande e expressivo (`assets/rosto/ref_*.jpg`), o campeão em ação, uma ideia própria ligada a um momento real da partida e 1 palavra amarela com contorno. Gerada pelo Codex (`agentes.codex_imagem`). Modelo: `imagens/capa_veigar_2026-11-26/capa_v1.png` ("CARREGANDO": o Bruno correndo com o Veigar nos ombros). O Veigar tem o rosto na sombra do chapéu e só os olhos amarelos.
- **Rita nos ganchos e na interação** (pedido do Bruno):
  - nos momentos de gancho entra a voz da Rita (`scripts/vozes_rita_gomes.py`, voz Kore), só com fatos reais;
  - no fim, uma enquete A/B que puxa comentário indiretamente;
  - já gravadas em `trabalho/amostras_2026-11-24/rita_gancho/`: o gancho da partida 2, o gancho da partida 3, a enquete "aceitaria o desafio?" e a enquete "quem carregou, Veigar ou Zilean?".
  - O Gomes está desligado desde 26/11 ("muito irritante").
- **Referências como inspiração, nunca cópia** (Bruno: "use as referências como referências"). Análise de 9 vídeos em `trabalho/referencias_2026-11-26/ANALISE.md`.
- **Shorts (amostra vertical v3 testada):**
  - layout com a webcam em cima e o jogo embaixo, com uma frase fixa na costura;
  - nas lutas, o jogo em tela cheia com a webcam num círculo dourado;
  - webcam em tela cheia na fala-chave;
  - legenda palavra por palavra e chips de kill com dados da Riot;
  - recorte do jogo que acompanha a luta (a câmera estava solta).
  - Script de modelo: `trabalho/amostras_2026-11-24/vertical_demo.py`.
- **Amostras para olhar** (saida/amostras_2026-11-24): `AMOSTRA_HORIZONTAL_v2.mp4` (44,6 s) e `AMOSTRA_VERTICAL_v3_final.mp4` (41,8 s). O Bruno ainda não avaliou essas duas.

## PRIVACIDADE (obrigatório)
- **Webcam separada (`entrada/CAM_*.mp4`):** mostra o sofá ao fundo com outra pessoa deitada. Usar SÓ recorte do rosto:
  - topo do Short: 780x578 em (470,200);
  - quadrado: 640x640 em (540,220);
  - tela cheia vertical: 450x800 em (665,160).
  - Nunca o quadro inteiro.
- **Conversa pessoal:** a gravação de 24/11 tem uma conversa pessoal entre partidas, de ~2460 a ~2590 s ("eu te amo, beijo, se cuida"). Nunca usar.
- **Voz do sup:** o voice do LoL foi gravado bem baixo na faixa 2 (som do jogo, sem a Rita). O sup fala inglês e xinga bastante. Pode usar com legenda traduzida e com os xingamentos cobertos nos Shorts. Clipes em `trabalho/amostras_2026-11-24/voz_sup/`.
- **Sem empresa nem linha.** O Bruno trabalha como "motorista de turno".

## Ferramentas novas (26/11)
- **Skill `reel`** (`~/.claude/skills/reel`): reel 9:16 de pessoa falando. No Windows, ver `WINDOWS_BRUNO.md`: usar `recursos/reel-venv` (opencv 4.x) e o whisper-cli em `C:\Users\brunn\bin`. Demo em `trabalho/reel_demo_2026-11-26/`.
- **`scripts/grafico_dano.py`:** gráfico estático, da versão antiga.
- **Músicas da Riot:** só a playlist Creator-Safe, com crédito. K/DA e músicas de evento fora da lista precisam de licença.

## Pendências
1. O pedido acima: 2 longos + 2–3 Shorts + capas + textos + prévia.
2. O Bruno avaliar `AMOSTRA_HORIZONTAL_v2` e `AMOSTRA_VERTICAL_v3_final`.
3. O Drive G: está desmontado desde o reinício. Copiar as prévias quando ele voltar.
4. **OBS, só se o Bruno pedir:** voice em faixa separada (captura do Riot Client).
5. **Pendências antigas:**
   - o longo agendado "Briguei com a IA…" tem a legenda queimada errada "FUDGE BLOOD" por volta de 6:12;
   - confirmar a licença das músicas do Suno;
   - a demo Kallaway v2 está sem avaliação.
