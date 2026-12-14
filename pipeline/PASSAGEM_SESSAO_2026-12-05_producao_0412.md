# Passagem 05/12/2026 — produção das gravações de 04/12 (P1 + live P2–P4)

Pedido do Bruno (05/12): conteúdo das gravações novas; referências JB Sniper (JDxqqVEnKa8: animação nos cards de item/runas,
ilustração do campeão) e Mylon (FI08tzjRQK4), sem copiar; capas com DUAS palavras + campeão ilustrado; transcrever tudo +
Riot; "historinhas com ilustração, Rita e Gomes narrando"; depois ligar cada Short ao longo da partida no YouTube.
Live NÃO publica inteira: cada partida = produção individual. Agradecer os 40+ inscritos (feito no longo P2, voz da Rita).
Item importante fechado = som (powerup / powerup_grande no Rabadon). Novas refs de capa (05/12): canal de Garen —
personagem fixo em anime/HQ, close com a vítima chorando/assustada, 0–2 palavras, meme ("NAH, I'D WIN").

## Partidas (live = entrada/2026-12-04 23-23-48.mp4; P1 = entrada/2026-12-04 22-35-51.mp4)
| P | match | resultado | rival | fim do banner (rec) | história |
|---|---|---|---|---|---|
| 1 | EUW1_8066030732 | V 9/4/11 | Kai'Sa (morta 6x) | 1677.4 (cliente c/ amigos em 1678.1) | "A Kai'Sa que pagou aluguel" |
| 2 | EUW1_8066088022 | V 5/4/8 → PROMOÇÃO PLATINA III | Samira (morta 3x) | 1872.4 (cliente em 1873.2) | "A Samira que desviava de tudo" |
| 3 | EUW1_8066140408 | D 5/8/4 → REBAIXAMENTO PLATINA IV | Miss Fortune | 5365.85 (cliente em 5366.1) | "Durou uma partida" |
| 4 | EUW1_8066177806 | V 6/3/2 | Xayah | ~6873 (conferir) | a fazer |
Promoção visível 1880–1992 (só recorte x0..1400,y0..788 / caixa 40,0,660,560 — lista de amigos x>1580 e chat y≈960).
Rebaixamento visível só 5372.0–5374.7 (depois placar com nicks). Bruno 5404.9–5409.6: "como que eu ganho duas partidas
seguidas e sou rebaixado?" (CAM em tela cheia); Rita 5411.4: "O sistema de ranqueada é complexo, cara."

## Arquivos (trabalho/producao_2026-12-04/)
- longo_partida.py (motor do longo; novidades 05/12: recortes pós-jogo [a,b,x,y,w,h,cap,"jogo"], trecho "CAM" em tela cheia
  c/ fundo desfocado (rembg), vozes_extra, enquete em 2 linhas, lapso curto não quebra, correções só em palavra inteira,
  vazamento das IAs no microfone vira legenda da Rita/Gomes (_quem_no_log/falas_vazadas)).
- edl_p1..p3.json; cartoes_v2.py <n>; sons_v2.py; extras_p2/ (agradecimento Rita+Gomes, conferido no Whisper).
- historias/historia_short.py + plano_p<n>.json + p<n>/roteiro.json + vozes; historias/arte.py (Codex; Samira com splash
  foi recusado → prompts sem splash).
- Saídas em saida/producao_2026-12-04/: longo_p1_veigar_kaisa_cliente.mp4 (565.8 s, verificado), longo_p2_veigar_platina.mp4
  (753 s; re-render p/ corrigir "AAkali"), historia_p1_kaisa_aluguel.mp4 (54.6 s), historia_p2_samira_platina.mp4 (57.9 s).

## Achados que o Bruno precisa saber
- FALA REAL: na 2.ª metade da live as vozes da Rita/Gomes saíram na caixa de som e entraram no microfone (espectador pediu
  fone). Só voz do Bruno (frases): P2 ≈32%, P3 ≈17%, P4 ≈17%, live ≈21% (o "52,9%" anterior estava inflado). P1 33% (outra métrica).
- Gravou em 1080p (não 1440p). Silêncio de 76 s na P1.
- Privacidade: o fim do P1 passava para o cliente com lista de amigos — corrigido; regra vale para todas.

## Estado (05/12 ~04:30)
- Histórias P1–P4 prontas (P3 46,6 s; P4 48,5 s "historia_p4_xayah_x1"; voz do Gomes vazada vira legenda GOMES via "ia" no plano).
- ACHADO DE PRIVACIDADE: entre a seleção e o jogo o cliente volta à tela inicial COM LISTA DE AMIGOS (~10–30 s):
  P1 241–248 (gravação P1), P2 170–200, P3 3504–3531, P4 5579–5588 (varredura automática das partidas inteiras: só esses).
  Motor novo: edl_pN.json "cliente": [[a,b,"corta"|"CAM"]] (CAM = rosto em tela cheia só a 100%). Cache dos trechos agora
  inclui o fim (b) no nome. Legendas da abertura agora saem também no começo (P4 tinha abertura sem legenda).
  Re-render dos 4 longos em andamento; P3 novo = 702,4 s (conferido sem cliente). Depois: refazer P3/P4 (só passe final)
  por causa da tolerância de 1 s nas legendas.
- Capas: saida/producao_2026-12-04/capas/capa_pN_A.jpg (ilustração HQ Codex + vítima, 2 palavras: PAGOU ALUGUEL / FUI
  PROMOVIDO / DUROU POUCO / ACEITA X1?) e capa_pN_B.jpg (rosto real da CAM + splash oficial). Script capas/capas.py.
  Conflito registrado: skill/dados pedem rosto real + splash; Bruno pediu ilustração + 2 palavras → as duas no Testar e comparar.
- Manifestos trabalho/producoes/veigar_2026-12-04_pN.json + lotes saida/lote_veigar_2026-12-04_pN.json (aprovado:false),
  textos em montar_lote.py. Agenda proposta: longos 05,06,07,08/12 22:00; histórias 08–11/12 21:00 (TikTok 20:00).
- Revisão estudio.py das histórias em andamento; falta longos, prévia, selar, producao.py checar.

## Estado final (05/12 ~04:40): 4 produções CONCLUÍDAS no producao.py checar
- Longos finais: P1 565,2 s · P2 751,0 s · P3 702,4 s · P4 725,9 s (sem cliente: varredura a 2 fps nos MASTERs).
- Falas de IA vazadas que não estavam no log: detectadas pelo volume (IA ≈ −30 dB × Bruno ≈ −19 dB) + tom (Rita > ~175 Hz,
  Gomes < ~150 Hz) → edl "forcar_ia" [[a,b,"rita"|"gomes"|"omitir"]]. Script: scratchpad vaza_volume.py (lógica descrita aqui).
- Revisão Gemini/Codex: histórias 9/9/8/9, longos 8/8/7/8; nenhuma crítica bloqueante; decisões em tratamento.json.
- Prévia: trabalho/estudio/previa_2026-12-05_0435.html. Lotes selados (aprovado:false). Capas juntas: capas/capas_todas_AB.jpg.
- Para corrigir no coach (não no vídeo): Gomes/Rita falam "abate", "Seu aliado Veigar morreu", "Nova York" (Yorick).
  FEITO 05/12: partida.py `_sou_eu()` (nick do evento ≠ activePlayer → saía "Seu aliado VOCÊ (Veigar)"); coach_live.py
  `girias()` em todo texto/ferramenta que vai às IAs (abate→kill, abatido→morto, York→Yorick) + `aviso_giria()` manda
  correção à sessão se a fala sair com a palavra (evento "giria_proibida" no diário). 62/62 testes. Falta teste em live.

## Pendente (ordem)
1. (feito) re-render, revisão, prévia, selar, checar.
2. (feito)
3. Entregar ao Bruno: prévia + "Onde você falhou" (1080p em vez de 1440p; 76 s de silêncio na P1; vozes das IAs vazando
   na caixa de som → usar fone; fala real ~17% na P3/P4; reação fraca na P2 para capa).
4. Só com "aprovado": publicar longos (públicos) → ligar cada Short ao longo no Studio; TikTok.
5. Drift: INSTALADO 05/12 com ok do Bruno, portátil 0.9.4 em recursos/drift_app/app/Drift/drift.exe (fonte em
   recursos/drift). MCP em BrunTosta/.mcp.json (`--mcp-stdio`, handshake testado; vale na próxima sessão). Não anima
   imagem parada: é editor (keyframes, efeitos, legendas). Estoque de mídia dele gasta cota, não usar sem ok.
6. Feedback do Bruno 05/12 sobre as histórias: (a) legenda não acompanhava a fala e não tinha animação → CORRIGIDO no
   motor: palavras_vozes.py (Whisper mede as palavras da Rita/Gomes → p<n>/vozes/palavras.json) + legenda Rift Pop
   (palavra acende na cor de quem fala, pop, palavra-chave com Anton + estrela). Só a história P1 foi refeita (amostra);
   o MASTER mudou, então o lote P1 precisa ser selado de novo. (b) "queria como anime": amou a arte, mas são imagens
   paradas → Bruno escolheu ANIMAÇÃO REAL GRÁTIS. Instalado: ComfyUI portátil em recursos/comfyui (Wan 2.2 TI2V 5B
   fp16 + umt5 fp8 + wan2.2_vae, ~20 GB). historias/animar.py <arte> --seed N (704x1056, 121 quadros, ~15 min/cena
   na RTX 3060). 1.ª tentativa (seed 7) inventou um personagem → reprovada; pedido mais rígido + negativo "new
   character"; seed 11 OK (anim/p1_gaiola_s11.mp4) → mandada ao Bruno, esperando ok antes das outras 10 cenas.
   Depois: trocar o plano "img" pelo vídeo na historia_short.py e refazer as 4 histórias + selar de novo.

## PUBLICADO 05/12 ~14:30 ("publica tudo" + "certo" do Bruno)
Histórias refeitas (legenda Rift Pop sincronizada + estrela fora do rosto), revisadas de novo (Gemini 9/10/9/9),
checar CONCLUÍDA nas 4. Agendados (conferido pela API, privados com publishAt):
P1 longo B-Z_ShlLQek 05/12 22:00 · história bgJMfGmGnPU 08/12 21:00
P2 longo piZavf7kzEA 06/12 22:00 · história g-WvCgZ3VwM 09/12 21:00
P3 longo JpS8jPKZqxw 07/12 22:00 · história nJ4I6YbJhnU 10/12 21:00
P4 longo 9YjJ5NiIThE 08/12 22:00 · história 1NoJbJyi45E 11/12 21:00 (1.º envio caiu por SSL; 2.º OK)
Falta: ligar cada Short ao longo no Studio (depois do longo público); Testar e comparar A/B; TikTok 20:00 (Bruno);
resposta do Bruno sobre memes de áudio (contestado: regra 6 + Content ID); teste do coach corrigido numa live.
Animação IA (Wan 2.2/ComfyUI) testada e DESCARTADA pelo Bruno ("ficou ruim", 15 min/cena); 20 GB em recursos/comfyui.
