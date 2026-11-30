# Inventário da restauração · 30/11/2026

Este inventário compara três fontes:

- **Projeto local atual:** `C:\Users\brunn\Videos\bruntosta-pipeline`, restaurado em 29/11 a partir do zip de 22/11, do HD antigo e das conversas até 27/11.
- **HD antigo:** `D:\Users\brunn\Videos\bruntosta-pipeline` e a pasta antiga do usuário, `D:\Users\brunn`.
- **Passagem de sessão de 27/11:** `PASSAGEM_SESSAO_2026-11-27.md`, na raiz do projeto local. Fica fora do Git porque tem dados pessoais.

## Código

| Item | Projeto local | HD antigo | Situação |
|---|---|---|---|
| Scripts e testes (`scripts/`, `tests/`, módulos da raiz) | completos | iguais | Nenhum `.py`, `.json`, `.md` ou `.txt` no D: é mais novo que no C:. Importados para `pipeline/` (ver `pipeline/MANIFESTO_IMPORTACAO.json`). |
| Geradores dos cartões (`cartoes_novos.py`, `gerar.py`, `sons.py`) | em `trabalho/amostras_2026-11-24/cartoes_animados/` | iguais | Importados no mesmo caminho dentro de `pipeline/`. |
| Motor HyperFrames (`package.json`, `package-lock.json`) | `trabalho/reel_demo_2026-11-26/motor/` | igual | Importado sem o `node_modules`. |
| Raiz do projeto (coach, teleprompter, `.bat`) | recuperada em 29/11 pelas conversas, conferida pelos `.pyc` de 26/11 | ausente | Importada. |
| Testes | 62/62 | — | 62/62 também em `pipeline/` neste repositório. |

## Dependências e versões que funcionam (30/11)

| Dependência | Versão | Onde | Como reinstalar |
|---|---|---|---|
| Python | 3.12.10 | `%LOCALAPPDATA%\Programs\Python\Python312` | `winget install Python.Python.3.12` (escopo de usuário) |
| Pacotes do pipeline | `pipeline/config/requirements_congelado.txt` | `.venv` na raiz do projeto local | `python -m venv .venv` e `pip install -r config/requirements_congelado.txt` |
| PyTorch com CUDA | 2.15.0+cu132 | `.venv` | índice cu132 do PyTorch; `torch.cuda.is_available()` = True |
| FFmpeg | 9.1, build gyan "full" com NVENC | PATH | `winget install Gyan.FFmpeg` |
| Node | 22.23.4, portátil | `recursos/node` (fora do Git) | copiar do HD antigo ou baixar o zip oficial do Node 22 |
| HyperFrames | 0.7.109 | `trabalho/reel_demo_2026-11-26/motor/node_modules` (fora do Git) | `npm ci` na pasta do motor, com o Node portátil no PATH |
| venv do reel (OpenCV) | cv2 4.14.0 | `recursos/reel-venv` (fora do Git) | copiado do HD antigo em 30/11; mesmo caminho e mesmo Python |
| venv do watch-skill | Python 3.12.10, com yt-dlp | `recursos/watch-skill-venv` e `~/.watch-skill` (fora do Git) | copiados do HD antigo em 30/11 |
| herk-edit-kit | — | `recursos/herk-edit-kit` (fora do Git, 587 MB) | copiado do HD antigo em 30/11 |
| Codex CLI | 0.171.0-alpha.13.2 | `WindowsApps\OpenAI.Codex_*\app\resources\codex.exe` | app Codex da Microsoft Store; `agentes.codex_exe()` procura nesse caminho |
| OBS | 33.0.3, com Aitum Multistream e Vertical Canvas | Program Files | plugins já reinstalados no C: |
| Git / GitHub CLI | 2.56.1 / 2.106.0 | winget | `winget install Git.Git` e `winget install GitHub.cli` |

## Fora do Git: onde fica cada coisa

| O quê | Onde |
|---|---|
| Gravação de 30/11 (`2026-11-30 01-49-46.mp4`, 1,8 GB) | `C:\Users\brunn\Videos\bruntosta-pipeline\entrada\` |
| Masters, capa e prévia de 30/11 | `C:\...\bruntosta-pipeline\saida\producao_2026-11-30\` |
| Arquivos para o TikTok de 30/11 | `C:\...\bruntosta-pipeline\saida\tiktok\2026-11-30_veigar\` |
| Vídeos antigos já renderizados (162 mídias, 34,7 GB) | `D:\Users\brunn\Videos\bruntosta-pipeline\saida\` |
| Trabalhos antigos (702 mídias, 34 GB) | `D:\Users\brunn\Videos\bruntosta-pipeline\trabalho\` |
| Gravações brutas antigas (`entrada/` de antes de 29/11) | **não existem mais**: não estão no D: nem no Drive |
| Código de 22/11 (sem mídia) | Drive: `Meu Drive/BrunTosta/Backups/BrunTosta_Backup_2026-11-22.zip` |
| Amostras de 23/11 a 26/11 | Drive: `Meu Drive/BrunTosta/` (`apresentacao_2026-11-23`, `amostras_2026-11-24`, `reel_demo_2026-11-26`) |
| Arte do Veigar e capa "CARREGANDO" aprovadas | `C:\...\bruntosta-pipeline\imagens\capa_veigar_2026-11-26\` (recuperadas de `D:\Users\brunn\.codex\generated_images`) |
| As 41 imagens geradas pelo Codex antigo | `C:\...\bruntosta-pipeline\imagens\codex_gerados_HD_antigo\` |
| Músicas presentes | `C:\...\bruntosta-pipeline\assets\music\` (`Breaking the Silence`, `Midnight Victory`; licença do Suno ainda não confirmada, pendência de 27/11) |
| Trilha licenciada da Biblioteca de Áudio (25 faixas, lista em `assets/music/LICENCAS.md`) | **perdida**: não está no D: nem no Drive; precisa ser baixada de novo do YouTube Studio |

O que não foi recuperado:

- `config/client_secret.json` e `config/token.json` (YouTube) e `config/riot_key.txt`: não existem no D:, no zip nem no Drive.
- A trilha licenciada (`assets/music/live`).
- As gravações brutas antigas.
- A pasta `AppData` antiga continua bloqueada por permissão. Ela só guarda configuração do OBS, que não faz falta.
