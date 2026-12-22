# Passagem 04/12 — engajamento + Rita/Gomes + OBS (LER INTEIRO no início)

Conversa considerada pelo Bruno "a melhor desde o começo". Continuar o MESMO raciocínio:
dados > estilo, cobrar o Bruno nos pontos críticos, passo a passo rápido ("não pode ser engatinhando"),
sempre dizer ONDE ele falhou sem ele precisar procurar.

## 1. Diagnóstico (03/12, dados reais) — skill mestra
- Skill: `~/.claude/skills/canal-crescimento/SKILL.md` (ler antes de editar/titular/capa/Short).
- Dados: `trabalho/diagnostico_2026-12-03/` (DIAGNOSTICO.md, dados.json, nicho_br.json, painéis .jpg).
- Gargalo = engajamento: ~40k impressões, poucos likes/comentários/inscritos.
- Shorts de "kills" = mais views, menos conversão; Shorts de IA/conflito = 2x likes, 3x inscritos.
- Longos: títulos de IA atraem 3x views mas só ~21% assistido; perde ~50% em ~40 s.
- Veigar = 2x a média; lives 30–66 views.
- Padrão BR 100k+: rosto real expressivo + splash oficial + 1 palavra/1 número grande + selo de série;
  título = desafio/opinião/pergunta, no máx. 1 número.
- Edição: nunca cortar fala da Rita/Gomes no meio; começar jogadas mais cedo; reenquadrar em vez de cortar.

## 2. Gravação (feito e verificado)
- OBS perfil "Lives": gravação 2560x1440 CQP 20 NVENC; live 1080p CBR 12000.
- Câmera Kiyo V2 X gravada à parte (Source Record "GRAVAÇÃO") em `entrada/CAM_*.mp4`, 1440p30, VBR 20000/máx 30000.
- Vertical (Aitum) em `entrada/Entrada-Vertical`.
- Pipeline preparado p/ 1440p: `config/layouts.json` chave "2560x1440"; `scripts/ler_kda.py` usa modelos 1080p.
  FALTA testar com uma partida real.

## 3. Fazer o Bruno falar (Passo 1 — feito, falta teste ao vivo)
- `provocador.py`: perguntas privadas da Rita (cochicho) SÓ no fone, por momento (seleção, carregamento,
  morte, kill, base, silêncio ≥150 s, fim); intervalo mín. 100 s; `PROVOCADOR=0` desliga; `--testar`.
  Áudios: `recursos/perguntas_rita/` (27). Toca via ffplay → OBS não captura.
- `scripts/medir_fala.py`: % de fala por gravação (faixa 0:a:1) → `trabalho/fala/historico.csv`.
  Base: 30,5% (Veigar 01/12). META: 30% → 50%. Cobrar após cada partida.

## 4. Rita na seleção (feito, falta teste ao vivo)
- `analista_selecao.py`: lê as 2 composições + build U.GG → runas/itens/feitiços validados no Data Dragon.
  Feitiços: Veigar e magos = Flash + TP; Miss Fortune adapta. Janela "Build da Rita" + fala.
- Tons em `coach_live.py` (PROFESSOR_COMUM): cochicho, tenso, raiva contida, medo, alívio — SEM histeria.
  Risco: mudar o timbre; se acontecer, desfazer só os tons.

## 5. Chat do LoL pelo OBS (feito, testando)
- `chat_obs.py`: pede quadro da fonte "Jogo lol" pelo obs-websocket (porta 4455, senha lida do config do OBS),
  Gemini lê só mensagens DIGITADAS ([Equipe]/[Todos]); traduz + sugere resposta em inglês (janela "Responder no chat").
  Teste em 8 recortes reais: 11/11 mensagens, 0 falsos.
- 04/12: WebSocket ativado pelo Bruno; conexão + senha OK. Quadro deu erro 702 "Failed to render screenshot"
  fora da partida (fonte do jogo sem imagem). PRÓXIMO: rodar `chat_obs.py --teste` COM a partida aberta.
- Pré-visualização do OBS pode ficar desligada: não afeta leitura, gravação nem live.

## Pendentes (ordem)
1. Partida real: testar provocador, build da seleção, tons, chat, gravação 1440p; depois `medir_fala` + cobrança.
2. Passo 2: embalagem padrão BR (títulos, capas, Shorts). 3: teste de dublagem em inglês (marcar IA).
4. Reavaliação semanal (`puxa.py`, `nicho_br.py`). Shorts sh1–sh3 do Veigar 2026-12-01_1244; retenção ~09/12.
5. Toda entrega de vídeo traz "Onde você falhou neste vídeo".

## Regras de segurança (sempre)
Nada publicado/agendado/apagado sem "aprovado". Nunca mostrar segredos de `config/` nem senha do OBS.
Apagar = Lixeira. Música só Riot Creator-Safe. Selo IA só em conteúdo 100% IA.
