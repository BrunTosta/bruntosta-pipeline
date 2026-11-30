# Restaurar o BrunTosta

1. Recupere o repositório e a cópia de mídia do Drive ou do HD. Compare a instalação atual com o HD antigo e com a passagem de 27/11. O resultado de 30/11 está no [inventário](inventario_2026-11-30.md).
2. Faça o inventário dos scripts e das dependências. Registre as versões que funcionam e como reinstalar cada uma (ver o inventário). Para trazer o código de novo do projeto local, rode `python pipeline/importar_do_projeto.py --origem <pasta do projeto>`.
3. Configure as credenciais pelo mecanismo local de cada integração. Os nomes das configurações e os testes estão abaixo, sem valores.
4. Recupere os assets essenciais e a trilha licenciada, com comprovante e localização do backup. Valide FFmpeg, Node e HyperFrames com uma renderização curta.
5. Abra a [produção de referência](../producoes/2026-11-30-veigar/README.md) e rode o checklist até a prévia. Verifique caminhos, áudio, vídeo, revisão e textos.

## Credenciais (nomes, nunca valores)

| Integração | Onde fica | Como configurar |
|---|---|---|
| Gemini | variável de usuário do Windows `GEMINI_API_KEY` (HKCU\Environment) | chave criada em aistudio.google.com → **Get API key**; gravar com `pipeline\scripts\configurar_segredos.ps1 gemini` (entrada mascarada) |
| Claude (coach e teleprompter) | variável de usuário `BRUNTOSTA_CLAUDE_KEY` | não use `ANTHROPIC_API_KEY`: com ela o Claude Code passa a cobrar pela API (diário, 14/11) |
| Codex | login do app Codex, conta do ChatGPT (`~/.codex/auth.json`) | abrir o app Codex e entrar; conferir com `codex login status` |
| YouTube | `config/client_secret.json` + `config/token.json` | `configurar_segredos.ps1 youtube -Json "<caminho do JSON OAuth>"`. O caminho é obrigatório: o script confere que é um cliente do tipo "Computador", copia o arquivo (sem mover nem procurar em Downloads), abre o navegador e lê a agenda. JSON novo: console.cloud.google.com → APIs e serviços → Credenciais → cliente OAuth "Computador" → **Adicionar secret**. Em modo de teste, o Google derruba a autorização em 7 dias |
| Riot API | `config/riot_key.txt` | `configurar_segredos.ps1 riot` (entrada mascarada) e depois `scripts/testar_riot.py`. A chave de 13/11 continua valendo em 30/11, então é uma chave pessoal, não a de desenvolvimento de 24 h. Chave nova: developer.riotgames.com → Dashboard |
| Cliente do LoL (LCU) | lockfile do cliente aberto | não precisa configurar; `scripts/riot_lcu.py` só lê com o cliente aberto |
| GitHub | Git Credential Manager (vem com o Git for Windows) | o primeiro `git clone` ou `git push` abre o login no navegador. Em 30/11, o `gh auth login --web` voltou ao prompt sem salvar o login, duas vezes. |

## Testes de restauração (30/11/2026)

| Integração | Teste | Resultado |
|---|---|---|
| Gemini | `agentes.gemini("Responda só: OK")` | OK (gemini-3.1-flash-lite). Chave restaurada do registro do Windows antigo, sem exibir o valor |
| Gemini: revisão | `estudio.py revisar` nos 3 masters de 30/11 | OK. Nota do Gemini: 8, 8 e 8. Pareceres em `producoes/2026-11-30-veigar/revisao/` |
| Gemini: voz da Rita | `scripts/vozes_rita_gomes.py` com 1 frase real | OK, 5,04 s, voz Kore. A transcrição bate com o texto pedido (`revisao/rita_teste_falas.json`) |
| Claude | `GET /v1/models` | HTTP 200 |
| Codex | `agentes.codex("Responda só: OK")` | OK, com login do ChatGPT |
| Codex: capas | fluxo de `agentes.codex_imagem` | CLI disponível; estilo de referência recuperado (`capa_v1.png` e `veigar_realista_v1.png`). Nenhuma capa nova gerada ainda (espera o Bruno pedir) |
| Riot (API oficial) | `testar_riot.py` (status EUW1, account-v1, match-v5) e `comparar_riot_lcu.py` | OK. Chave restaurada do backup de 13/11 (HD externo). A última partida é EUW1_8061310579 (Veigar), e os 11 campos que a API oficial e o cliente do LoL têm em comum são idênticos. A API ainda confirma a rota MIDDLE e mostra as torres na timeline |
| Cliente do LoL (LCU) | histórico + timeline da partida mais nova | OK. Fornece estatísticas finais, itens finais, runas, kills, assistências, objetivos e ouro por minuto. **Não** fornece compras de itens, rota oficial, fragmentos de runa nem o horário de início do jogo (medir pelo HUD) |
| YouTube | autenticação + leitura da agenda (`processar.checar_youtube`) | OK. `client_secret.json` restaurado do backup de 13/11 e token novo autorizado pelo Bruno em 30/11. Agenda lida: 6 Shorts de 30/11 a 05/12, às 21:00 |
| Backup | `scripts/backup_producao.py veigar_2026-11-30 --destino E:\` | OK: 101 arquivos (6,49 GB) conferidos por sha256 no HD externo, nas versões v1 |
| Renderização | Node, HyperFrames, NVENC e CUDA; cartões e masters de 30/11 renderizados | OK |
| Testes automatizados | `pytest tests` (em `pipeline/` e no projeto local) | 62/62 neste ambiente. Os testes do coach gravam logs em `pipeline/entrada/` e `pipeline/trabalho/coach_lol/`, que agora estão no `.gitignore` |
| Checklist da produção | `producao.py checar veigar_2026-11-30` | CONCLUÍDA |

## Falta validar numa instalação limpa

Tudo acima foi testado **nesta** máquina, depois da restauração. Nada disso foi testado do zero, só com o repositório. Falta conferir:

1. **Recriar o `.venv`** a partir de `pipeline/config/requirements_congelado.txt` num Python 3.12 novo, incluindo o torch com CUDA (cu132).
2. **`npm ci` no motor HyperFrames** a partir do `package-lock.json` versionado, com o Node 22 portátil, e renderizar um cartão.
3. **Copiar `recursos/`** (Node, venvs do reel e do watch, herk-edit-kit, Data Dragon completo com imagens) **e `assets/`** (rosto, músicas, fontes) do backup: hoje eles só existem no projeto local e no HD.
4. **Rodar `pytest tests` a partir do clone** com um `.venv` novo. Até agora usei o `.venv` do projeto local.
5. **Rodar a produção de 30/11 a partir do repositório:** os scripts de `producoes/2026-11-30-veigar/scripts/` calculam caminhos a partir do projeto local (`RAIZ = AQUI.parents[1]`) e ainda não rodam direto do clone.
6. **Refazer as credenciais** com `configurar_segredos.ps1` (YouTube com `-Json`, Riot, Gemini) e o login do Codex.
7. **OBS e plugins** (Aitum Multistream, Vertical Canvas) e os perfis da live.
