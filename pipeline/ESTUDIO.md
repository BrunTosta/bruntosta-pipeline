# BrunTosta AI Studio — como a equipe de IAs trabalha (21/11/2026)

O Bruno fala com **um só agente: o Claude Code** (o coordenador). O coordenador decide quem faz o quê e junta os
resultados. O Bruno não precisa copiar nada de uma IA para outra.

## Quem faz o quê (testado em 21/11)

| Agente | Como é chamado | Para quê | Estado |
|---|---|---|---|
| **Claude Code** (coordenador) | é a sessão de chat | decide, edita (Python/ffmpeg), corrige, monta a prévia, publica após "aprovado" | operacional |
| **Gemini** (Google) | API, chave `GEMINI_API_KEY` do Windows, **plano grátis** | assiste ao vídeo renderizado: gancho, tempo morto, problemas, nota; confere se o título é fiel; compara miniaturas | operacional, mas só modelos Flash (Pro = cota 0) e às vezes lento (5 s a 3 min) |
| **Codex / ChatGPT** (OpenAI) | `codex exec` (app Codex instalado, assinatura do Bruno, GPT-5) | crítica de narrativa, títulos, descrições (YouTube/TikTok/Facebook), **gera as miniaturas** (imagem) | operacional |
| Antigravity (Google, dentro do OpenBot) | `antigravity.exe -p` | Gemini mais forte via conta Google | **precisa de login do Bruno** no terminal (uma vez) |
| OpenBot (Editor / Revisor / Coach) | app desktop | agentes de chat antigos | sem API para automação; fica como opcional |

## Como eles se comunicam

Por **arquivos**, numa pasta por vídeo: `trabalho/estudio/<nome_do_video>/`

1. `fatos.json` — o coordenador escreve o que é verdade (Riot + transcrição). Ninguém pode inventar fora disso.
2. `parecer_gemini.json` — o Gemini assiste e escreve.
3. `parecer_codex.md` — o Codex lê os fatos **e o parecer do Gemini**, critica os dois e diz o que aplicar e o que não.
4. O coordenador aplica o que faz sentido, re-renderiza e compara com a versão anterior.
5. `embalagem.json` — o Codex escreve 4 títulos + descrições + 2 conceitos de miniatura; o Gemini (que viu o vídeo)
   marca quais títulos são fiéis; o Codex gera as imagens; o Gemini escolhe a miniatura mais legível no celular.
6. `trabalho/estudio/previa_*.html` — prévia para o Bruno: vídeo, miniaturas, títulos, descrições, plataforma e horário.

Toda chamada fica em `relatorios/agentes_log.jsonl` (agente, modelo, tempo, sucesso/erro). Sem chaves.

## Comandos

```
.venv\Scripts\python.exe scripts\estudio.py status
.venv\Scripts\python.exe scripts\estudio.py revisar <video.mp4> --fatos <fatos.json>
.venv\Scripts\python.exe scripts\estudio.py embalar <video.mp4> --fatos <fatos.json> [--rosto frame.png]
.venv\Scripts\python.exe scripts\estudio.py previa <video1.mp4> <video2.mp4> ...
.venv\Scripts\python.exe scripts\estudio.py armazenamento     (só relatório; nada é apagado)
.venv\Scripts\python.exe scripts\estudio.py relatorio         (chamadas e falhas por agente)
```

## Checklist da produção (a regra está em AGENTS.md, item 8)

```
.venv\Scripts\python.exe scripts\producao.py nova <id> --gravacao "entrada/<gravação>.mp4" --campeao "X"
.venv\Scripts\python.exe scripts\producao.py checar <id>      (lista [x]/[ ]; código 1 se faltar algo)
.venv\Scripts\python.exe scripts\producao.py listar
.venv\Scripts\python.exe scripts\estudio.py tratamento <video.mp4>   (lista as críticas dos agentes para decidir)
```
O checklist confere: longo, Shorts da mesma partida, miniatura, textos, linguagem, fatos x Riot, revisão, críticas
decididas (defeito com "bloqueia" só passa corrigido), consistência longo/Shorts/lote/Riot, prévia e lote.

## Fluxo de "Produza o conteúdo da minha última partida"

1. Coordenador acha a gravação nova em `entrada/` e roda `scripts/processar.py` (verificar → detetar → transcrever → Riot).
2. Coordenador escolhe os momentos e edita (longo + Shorts) com os scripts atuais (`short_dia.py`, `longo_dia_19-11.py` como modelo).
   Quando ajudar a decisão (sem obrigação nem quantidade mínima, DIRETRIZES B3b): estudar referências de outros criadores
   de LoL/gaming com a ferramenta que fizer sentido (`referencias.py analisar <link>`: o Gemini assiste pelo link; o Codex
   só sintetiza texto). Técnica promissora vira experimento em C, nunca efeito obrigatório. `referencias.py registro`.
3. `estudio.py revisar` em cada vídeo → aplica o que for bom → re-renderiza (no máximo 2 rodadas).
4. `estudio.py embalar` → títulos, descrições, miniaturas.
5. `estudio.py previa` → o Bruno vê tudo e escreve "aprovado" ou pede mudanças.
   Fora de casa: `previa_remota.py enviar <lote>` copia os MASTERs (SHA conferido) para `G:\Meu Drive\bruntosta-previas`
   (privado na conta Google do Bruno; ele abre no app do Drive). `--leve-longo` junta uma PREVIEW 1080p30 do longo para
   dados móveis. Depois do "aprovado": `previa_remota.py limpar <lote>` (Lixeira). Em casa: `previa_lan.py` (Wi-Fi).
6. Publicação: YouTube por `processar.py --publicar <lote>` (API); TikTok pelo TikTok Studio (sem API; o VERTICAL
   original passa de 10 MB, então o Bruno arrasta o arquivo e o coordenador prepara legenda/horário em `saida/tiktok/<data>/`);
   Facebook: ainda não ligado.
7. Métricas: `scripts/metricas.py` (YouTube Analytics) depois de 48–72 h.

## Limites técnicos (as regras ficam em AGENTS.md e DIRETRIZES.md)

- Gemini e Codex nunca recebem `config/` (client_secret, token, riot_key). O Codex roda numa pasta temporária isolada.
- Todo texto que sai das IAs passa por `checar_texto()` (linguagem) e, com `--riot`, por `fatos_riot.checar_texto()` (fatos).
- O resumo de regras que os agentes recebem é lido do bloco PARA_AGENTES do `DIRETRIZES.md` (mudou lá = mudou para eles).
- Custos: Gemini grátis (cota diária; se esgotar, o pipeline continua sem ele); Codex usa a assinatura do ChatGPT.

## Evolução de 21/11 (tarde): referências, identidade, build e fatos

| Peça | Arquivo | O que faz |
|---|---|---|
| **Diretor de Referências** | `scripts/referencias.py` | busca vídeos de LoL no YouTube (API do canal), o **Gemini assiste pelo link** e extrai técnicas; biblioteca em `referencias/biblioteca/`; o **Codex** escreve `GUIA.md`. O resumo do guia entra em toda revisão do `estudio.py revisar`. |
| **Identidade visual** | `config/identidade_visual.md` | tipografia, cores por campeão, cartões, miniaturas, aberturas (em uso / proposta / hipótese) |
| **Overlays de build** | `scripts/overlays_build.py` | cartão de runas no início (sem itens), aviso de item completo no minuto real, build final; `chip_build(t)` para Shorts |
| **Fatos da Riot** | `scripts/fatos_riot.py` | fatos oficiais da partida para os agentes; bloqueia título/descrição com multikill ou resultado que a Riot não registrou |
| **Rosto real nas capas** | `assets/rosto/ref_*.jpg` | recortes só do rosto da webcam; o `embalar` usa sozinho |

Comandos novos:
```
.venv\Scripts\python.exe scripts\referencias.py rodada --n 6     (pesquisa + análise de vídeos novos)
.venv\Scripts\python.exe scripts\referencias.py guia             (atualiza o GUIA.md)
.venv\Scripts\python.exe scripts\overlays_build.py pecas         (gera os cartões de teste)
.venv\Scripts\python.exe scripts\estudio.py embalar <video> --fatos f.json --riot trabalho/<proj>/riot_jN.json
```

Limites conhecidos:
- Geração de imagem: só o Codex (conta ChatGPT, sem API paga). Gemini Imagem = cota 0 no grátis.
- "Vídeo relacionado" dos Shorts: a API do YouTube não tem esse campo; só no YouTube Studio (navegador), no momento
  de publicar, com o "aprovado".
- O mapa de tempo do longo é por roteiro: `overlays_build.mapa_longo_19_11()` serve de modelo para os próximos longos.

## Produção completa a partir da gravação crua (testado em 21/11 com a gravação de 20/11 00:26)

```
1. .venv\Scripts\python.exe scripts\processar.py "entrada/<gravação>.mp4"         (verificar, detetar, transcrever, Riot, mix)
2. .venv\Scripts\python.exe -X utf8 -c "import sys;sys.path.insert(0,'scripts');import rede_ipv4,riot_extra;riot_extra.para_projeto('<proj>')"
3. .venv\Scripts\python.exe -X utf8 scripts\transcrever_completo.py <proj>          (Whisper na gravação inteira)
4. .venv\Scripts\python.exe -X utf8 scripts\ritmo_dia.py <data> roteiro  e  ... mapa
5. o coordenador lê trabalho/dia_<data>/roteiro.txt e escreve as configs em trabalho/producoes/config/:
     longo_<nome>.json  (partida, abertura fria, gancho, capítulos)  e  shorts_<nome>.json  (trechos, ganchos, recorte da webcam)
6. set LONGO_CFG=<config> && .venv\Scripts\python.exe -X utf8 scripts\longo_dia_19-11.py      (grava também roteiro.json)
7. .venv\Scripts\python.exe -X utf8 scripts\overlays_build.py longo <longo.mp4> <riot_jN.json> <roteiro.json> <saida.mp4>
8. set SHORTS_CFG=<config> && .venv\Scripts\python.exe -X utf8 scripts\short_dia.py
9. estudio.py revisar / embalar (cada vídeo)  ->  estudio.py tratamento  ->  decidir cada crítica  ->  previa
10. producao.py nova / checar  (só conclui com tudo: inclusive críticas tratadas e consistência com a Riot)
```
Sem configuração, `longo_dia_19-11.py` e `short_dia.py` continuam fazendo exatamente o de 19/11.

## MASTER, VERTICAL e PREVIEW (regra 10, 22/11)
`scripts/integridade.py` classifica todo vídeo:
- **MASTER**: longo horizontal final (≥ 1920x1080, ~20 Mbps). É o único que vai ao canal. Nunca recomprimido nem substituído.
- **VERTICAL**: Short final (≥ 1080x1920). Mesmo status do MASTER.
- **PREVIEW**: `celular_*`, `celular_leve_*`, `_leve_*`, `_rev720_*`, `preview_*` ou qualquer arquivo com menos de 1080 no lado menor. Serve só para transporte e conferência de conteúdo. Nunca vai ao canal e nunca é fonte de auditoria visual final.

Fluxo da revisão:
1. `estudio.py revisar <MASTER>` recusa PREVIEW e grava em `revisao.json` a ficha do MASTER: caminho, sha256, data, resolução, fps, bitrate.
2. Gera a cópia `_rev720_<nome>_<sha12>.mp4` (720p30, CRF 23) que o Gemini assiste.
3. Os papéis ficam registrados no próprio `revisao.json`:
   - **Gemini**: assiste à cópia de revisão.
   - **Codex**: NÃO vê o vídeo; só critica o parecer do Gemini.
   - **Local**: `scripts/checagem_tecnica.py medir|visual <MASTER>` → `tecnica.json`, com loudness, true peak, alinhamento A/V, telas pretas e quadros PNG em resolução original inspecionados pelo coordenador.
4. Revisões anteriores vão para `trabalho/estudio/<nome>/_antigas/`, sem ser apagadas.

`producao.py checar` (para produções criadas a partir de 22/11) só aceita:
- revisão e `tecnica.json` com o MESMO sha256 do arquivo atual;
- lote selado (`integridade.py selar <lote>`).

Na publicação, `processar.py --publicar` e `publicar_youtube.py`:
- recalculam o sha256 de cada item;
- se algum mudou, gravam `aprovado: false` e `aprovacao_invalidada` no lote e não enviam.

Lotes com data anterior a 22/11 (ex.: MF 27/11) não são tocados.

Prévia de boa qualidade: `scripts/previa_lan.py saida/<pasta>`. É um servidor só de leitura, só na rede local, com endereço de código aleatório, que serve os MASTER/VERTICAL originais e desliga sozinho em 3 h.

## Chat da live: workers + barramento local (22/12)
| Peça | O que faz |
|---|---|
| `workers_chat.py` | um processo por rede (YouTube, Twitch, Kick, TikTok); reabre o que cair; a Rita e o painel abrem sozinhos |
| `barramento_chat.py` | SQLite em `trabalho/barramento/chat.db`; sem porta de chat aberta; guarda 48 h; cada leitor continua de onde parou |
| `chat_youtube_web.py` | chat do YouTube pela página pública: sem API, sem login, sem cota |
| `chat_youtube.py` | usa a página; se falhar, a API oficial cobre 10 min (30 se bloquear), com teto de cota |

- Ver o estado: `.venv\Scripts\python.exe workers_chat.py --estado`. Registro: `trabalho/barramento/workers.log`.
- `COACH_LIVE_BARRAMENTO=0` volta a Rita ao jeito antigo · `COACH_YT_RESERVA=0` nunca usa a API · `COACH_YT_VIDEO=id` força uma live não listada · `COACH_COTA_CHAT=6500` teto da reserva.
