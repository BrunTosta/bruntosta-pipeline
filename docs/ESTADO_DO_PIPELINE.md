# Estado do pipeline BrunTosta

Atualizado em 22/12/2026 pelo Claude Code, a partir do código que roda no PC. É a porta de entrada para qualquer IA ou pessoa que vá ajudar. Para discutir, use a issue "Discussão: estado e rumo do pipeline".

## O que é
Um canal de League of Legends em português (YouTube, TikTok, Instagram, Twitch e Kick) com uma IA de voz, a **Rita**, que joga junto, conversa e lê o chat ao vivo. O pipeline grava a live, escolhe as histórias, edita, confere, publica e mede.

Uma pessoa só decide tudo e joga. O gargalo é a atenção dela: toda proposta deve **tirar** trabalho e decisões, não acrescentar.

## Como as peças se ligam
```
JOGO + OBS ──► gravação (jogo, webcam separada, vozes separadas)
   │                         │
   ▼                         ▼
RITA (coach_live.py)      EDIÇÃO: transcrever ► escolher a história ► montar ► capa e textos
   ▲        │                │
   │        └► registros ────┘   (falas, chat e clipes que a Rita marcou)
   │                         ▼
BARRAMENTO (SQLite)       TRAVAS ► prévia ► lote ► publicar ► medir ► kaizen
   ▲
WORKERS: YouTube · Twitch · Kick · TikTok
```

| Bloco | Arquivos principais | Situação |
|---|---|---|
| Voz ao vivo | `coach_live.py` (5,6 mil linhas), `rita_prompt.py`, `rita_amizade.py`, `diretor_chat.py` | em uso |
| Fatos do jogo | `partida.py`, `selecao.py`, `loja.py`, `conhecimento_lol.py`, `olho_lance.py` | em uso; os lances vistos na tela não chegavam à fala até 22/12, falta medir a correção |
| Chat | `workers_chat.py`, `barramento_chat.py`, `chat_youtube_web.py`, `chat_tiktok.py`, `chat_twitch_kick.py`, `chat_instagram_tela.py` | novo em 22/12; testado com live de terceiros, falta live própria |
| Painel e OBS | `painel_live.py`, `cenas_auto.py`, `molduras_obs.py`, `scripts/obs_*.py` | em uso |
| Edição | um motor por produção em `trabalho/<produção>/`, mais `scripts/short_v2.py`, `scripts/transcrever*.py` | funciona, mas espalhado |
| Travas | `scripts/producao.py`, `checagem_tecnica.py`, `conferir_master.py`, `fatos_riot.py`, `trava_elementos.py` | em uso |
| Publicação | `scripts/publicar_youtube.py`, `processar.py`; TikTok e Instagram pelo Metricool | em uso; TikTok e Instagram exigem passo manual |
| Medição | `scripts/metricas.py`, `sincronizar_canal.py`, `relatorio_saidas_live.py` | em uso |

Comandos de cada etapa: [`pipeline/ESTUDIO.md`](../pipeline/ESTUDIO.md).

## Regras que nenhuma IA muda sozinha
Estão em [`pipeline/AGENTS.md`](../pipeline/AGENTS.md) e valem sempre. As que mais pegam:
- Publicar, apagar, gastar ou falar em nome do dono só com autorização dele.
- Só dados reais da Riot; fala só se estiver no áudio.
- Nada sai da tela sem perguntar.
- Chaves, tokens e dados pessoais nunca vão para o Git, nem em exemplo.
- O merge é do dono do repositório.

## Cota da API do YouTube
Custos conferidos na [documentação oficial](https://developers.google.com/youtube/v3/determine_quota_cost) em 22/12/2026. A cota comum é de 10.000 unidades por dia e renova à meia-noite do Pacífico (08:00 em Lisboa).

| Uso | Custo | Situação |
|---|---|---|
| Ler o chat da live | 5 por leitura | era cerca de 80% do gasto; **agora 0**, a leitura é pela página pública |
| Espectadores no painel | 1 a 2 por leitura | **agora 0** |
| Enviar vídeo | não usa a cota comum | limite próprio de 100 por dia |
| Pesquisar | não usa a cota comum | limite próprio de 100 por dia |
| Trocar título, descrição ou capa | 50 cada | baixo |
| Enviar legenda | 400 | maior gasto que sobrou; só nos longos |
| Listar vídeos e comentários | 1 | baixo |

A API oficial só volta ao chat como reserva, por 10 minutos, se a página falhar. Criar vários projetos para somar cota não está em discussão: arrisca o acesso do canal.

## Problemas conhecidos
1. **`coach_live.py` grande demais.** Voz, chat, jogo e regras no mesmo arquivo; uma mudança pequena quebra outra parte.
2. **Edição sem motor único.** Cada produção copia e adapta o motor anterior.
3. **Duas versões das correções de 18 a 20/12.** A branch `fix/2026-12-18-fechar-pendencias-30dias` resolve os mesmos problemas com outro código, que nunca chegou ao PC.
4. **PC e GitHub andam separados.** O que vale é o PC; o repositório é uma cópia tirada com `pipeline/importar_do_projeto.py`.
5. **Muita coisa só se prova ao vivo.** Não existe simulador de live.
6. **Disco.** Gravações enchem o C:; a mudança para outro disco está pendente.
7. **Testes antigos do Gomes.** A segunda voz saiu em 16/12, mas parte do código e dos testes ainda a menciona.

## Como ajudar
1. Leia este arquivo, o `AGENTS.md` e o `ESTUDIO.md`.
2. Escreva na issue de discussão **antes** de mudar algo grande: o problema, a evidência (arquivo, linha ou número), a proposta e o que pode dar errado.
3. Uma branch e um PR por mudança, com o que foi testado e o que não foi.
4. Discorde com motivo. Opinião de uma IA não vira regra sem dado ou decisão do dono.
