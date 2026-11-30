# Identidade visual BrunTosta — v1 (21/11/2026)

Status: **em uso** = já está no pipeline; **proposta** = espera o OK do Bruno; **hipótese** = testar e medir.

## O que é forte no canal (preservar)
- Reação real do Bruno na webcam (gorro de Papai Noel, humor, autoironia). Webcam gravada no jogo fica como está.
- Rita e Gomes, as IAs comentaristas: discutem, erram o placar, dão bronca. Isso é a personalidade do canal.
- Partida real: nada inventado. Kill, item, runa e resultado só com dado da Riot.

## Tipografia (em uso)
| Uso | Fonte | Observação |
|---|---|---|
| Títulos de capítulo, gancho, cartões de jogo | **Anton** (assets/fonts) | caixa alta, contorno escuro |
| Legendas de fala | Segoe UI Black 60 | branco, contorno roxo-escuro #1E0C14, sombra |
| Textos pequenos dos cartões | Arial Bold | 16–20 px, cor ouro do tema |

## Cores (em uso)
- Base do canal: **noite roxa + ouro hextech** (#0B0318 / #C8AA6E / brilho #FFD84A).
- Cada campeão tem o seu tema em `config/temas_kit.json` (Veigar: roxo do vazio; Miss Fortune: carmesim + ouro pirata;
  outros: azul hextech). Os cartões de build herdam essas cores sozinhos.
- Falas com cor por pessoa: Bruno branco; Rita chip rosa "RITA · IA"; Gomes chip azul (em uso nos Shorts).

## Informação de jogo (em uso desde 21/11 — `scripts/overlays_build.py`)
- **Início:** cartão campeão + runas + feitiços (sem itens). 7 s, meio-esquerda.
- **Item completo:** aviso de 4 s no minuto da compra, com a build até ali em miniatura.
- **Fim:** VITÓRIA/DERROTA + KDA + dano + farm + build final na ordem real.
- **Shorts:** `chip_build(t)` só quando o item explica o lance (ex.: Gume do Infinito logo antes da luta final).
- Regras: um cartão por vez, nunca em cima do placar/minimapa/barra de itens, entra deslizando 0,35 s e sai com fade.
  Nunca mostrar a build final no começo.

## Legendas e ritmo (em uso)
- Fala que entra no vídeo vai a 100% (nunca acelerada nem cortada no meio); time lapse 300–500% só no silêncio (música leve).
  O QUE entra é escolha editorial (DIRETRIZES B1b, 22/11).
- Legendas palavra a palavra nos Shorts; frases no longo.

## Miniaturas (em uso desde 21/11)
- Ferramenta: **geração de imagem do Codex** (conta ChatGPT do Bruno). Gemini Imagem: cota 0 no plano grátis.
- Estilo: ilustração cartoon vibrante, contornos grossos, o **rosto real do Bruno** (fotos em `assets/rosto/`),
  o campeão "inspirado em" (sem copiar arte oficial), 2–4 palavras grandes em amarelo com contorno preto.
- Duas opções por vídeo; o Gemini escolhe a mais legível no celular; o Bruno decide.
- O texto da capa precisa bater com a Riot (ex.: NÃO escrever "quadra kill" quando foi triple).

## Aberturas e encerramentos
- **Em uso:** cold open de 3–9 s com o lance ou a reação mais forte, depois o gancho em Anton.
- **Proposta:** encerramento padrão de 6–8 s = cartão final de build + veredito da Rita/Gomes + chamada para o
  próximo vídeo (sem tela parada).
- **Hipótese (guia de referências):** reação do Bruno em tela cheia por ~1 s logo depois do clímax; replay curto
  a 0,5x com zoom discreto para explicar a decisão do ADC. Testar num longo e medir a retenção.

## Efeitos sonoros e transições
- **Em uso:** graves suaves, sem "pim" agudo; sem pack de memes (regra de licença).
- **Proposta:** um único "whoosh" curto da Biblioteca de Áudio do YouTube para entrada de cartão e de capítulo.
