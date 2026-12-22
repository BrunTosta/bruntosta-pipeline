# Pipeline

Código importado do projeto local `bruntosta-pipeline` em 30/11/2026. O layout e os pontos de entrada originais foram preservados: os caminhos aqui dentro são os mesmos da raiz do projeto local. A origem e o sha256 de cada arquivo estão em [MANIFESTO_IMPORTACAO.json](MANIFESTO_IMPORTACAO.json). O que ficou fora do Git e onde está fica no [inventário](../docs/inventario_2026-11-30.md).

| Pasta ou arquivo | O que é |
|---|---|
| `AGENTS.md`, `DIRETRIZES.md`, `ESTUDIO.md` | Regras obrigatórias, diretrizes criativas e comandos do estúdio, do projeto original |
| `scripts/` | Ingestão, Riot (`riot.py`, `riot_lcu.py`), edição, cartões, revisão (`agentes.py`, `estudio.py`), checklist (`producao.py`), publicação (`publicar_youtube.py`, `processar.py`) |
| `scripts/configurar_segredos.ps1` | Configura YouTube, Riot e Gemini na máquina sem colar chave no chat |
| `tests/` | 62 testes (`python -m pytest tests`, a partir desta pasta) |
| `*.py` da raiz e `.bat` | Coach ao vivo (Rita), teleprompter, chat e atalhos de início |
| `config/` | Só configuração técnica. Segredos e anotações pessoais ficam fora do Git |
| `recursos/ddragon/16.23.1/` | Dados públicos da Riot (JSON) na versão fixada pelos testes |
| `trabalho/amostras_2026-11-24/` | Geradores dos cartões aprovados (runas e fim de partida) e o modelo vertical |
| `trabalho/reel_demo_2026-11-26/motor/` | Motor HyperFrames (`npm ci` para instalar; o render usa `node_modules/.bin/hyperframes`) |
| `importar_do_projeto.py` | Refaz a importação a partir do projeto local, com varredura de chaves |

Para rodar, siga o [guia de restauração](../docs/restauracao.md). Enquanto a migração não terminar, a produção roda no projeto local, onde estão `.venv`, `recursos/`, `assets/` e as mídias. Este diretório é a cópia revisável do código.

Scripts que servem só a uma produção acompanham a ficha dela (ex.: `producoes/2026-11-30-veigar/scripts/`).
