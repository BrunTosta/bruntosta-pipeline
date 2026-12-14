# Passagem de sessão: 15/11/2026

Cole este arquivo (ou só o caminho dele) no começo da conversa nova.
Substitui o `PASSAGEM_SESSAO_2026-11-14.md`, que fica guardado como histórico.

## Antes de tudo
1. Leia `CLAUDE.md`, `AGENTS.md`, o fim de `config/aprendizados.md` e o fim de `config/diario_chatgpt.md`.
2. O teste do ChatGPT (30 dias, até ~13/12) continua. As sessões do Claude rodam em paralelo. Material "fora do teste" está em `D:\bruntosta-backup\fora_do_teste`.
3. Lembre o Bruno da ideia favorita dele, **Histórias do Turno**, até o piloto sair.
4. Regras fixas desta fase:
   - não publicar, agendar, apagar nem reenviar nada sem um "aprovado" explícito;
   - módulos novos ficam desligados por padrão;
   - nunca inventar evento, número ou fala;
   - responder em PT-BR com gíria gamer (kill, dano) e contestar com motivo quando discordar.

## Feito em 14–15/11 (tudo novo, nenhum script antigo do pipeline foi alterado)
| Fase | O quê | Onde |
|---|---|---|
| Biblioteca | 8 referências e 32 técnicas | `referencias/biblioteca/` (`refs.json`, `tecnicas.json`, `INDICE.md`) |
| Planos | organização, motor editorial, melhorias v2, política de memes | `referencias/*_2026-11-14.md` |
| F3 | 3 cards e 3 gráficos com dado real (amostras) | `scripts/amostras_f3.py`, `saida/amostras_f3/` |
| F4 | aprovados: **Manchete** (card recorrente), **Forja** (impacto), **Curva** (narrativa), **Duelo** (comparação); SFX sintetizados; miniatura item-neon | `scripts/amostras_f4.py`, `sfx_f4.py`, `miniatura_item_neon.py`, `recursos/kit/modelos_f4/`, `config/overlays_f4.json` (`ligado:false`), `config/zonas_seguras.json` |
| F5 | motor editorial só de análise (sinais, detectores, papéis narrativos); 12 testes passando | `scripts/motor_*.py`, `scripts/test_motor_editorial.py`, `config/motor_editorial.json` (`ligado:false`) |
| V2.0 | longo de 12:11 e 2 Shorts da partida 1 de 10/11 (Veigar 13/10/14), refeitos da gravação original | `saida/v2_partida1_2026-11-10/` (ver o `ENTREGA_V2.md` de lá); código em `scripts/producao_v2_partida1.py` e `scripts/miniaturas_v2_partida1.py` |

Resultado da V2.0:
- **Longo:** -14,4 LUFS, 41 trechos, 35 legendas reais, 0 telas pretas. Capítulos em 0:00, 0:31, 2:46, 4:15 e 8:03.
- **Short A**, "Não consegui nem apertar meu R": 50 s, momento de 11:16–12:45 de jogo.
- **Short B**, "Conteúdo de qualidade": 45 s, momento de 43:42–45:52 de jogo.
- Nenhum dos dois repete os Shorts já agendados.

## Esperando o Bruno (não fazer nada sem resposta)
1. **Aprovar ou ajustar a V2.0** (o longo e os 2 Shorts).
2. **Decidir o que fazer com o longo agendado para 16/11 20:00** (`e9MihHnET80`, 13:07, o arquivo não existe mais no disco).
   - Minha recomendação é substituir: deixar esse privado e sem data, e subir a V2.0 no lugar.
   - O agendamento ainda não foi tocado.
   - **Atenção:** se ele não responder antes de 16/11 20:00, o vídeo antigo sai normalmente.
3. **Escolher títulos e miniaturas** (as opções estão no `ENTREGA_V2.md`).
4. **Data dos 2 Shorts novos:** a partida 1 já tem Shorts em 14, 17, 19 e 21/11. A sugestão é soltar depois de 21/11.
5. **Regra 6 do AGENTS.md (memes):** a proposta está em `referencias/PROPOSTA_AGENTS_regra6_2026-11-14.md`. Ela **ainda não foi aprovada**, então não mexer no AGENTS.md.
6. **Marcar as 10 cenas do F5** em `saida/motor_f5/marcacao_bruno.md`.

## Próximas tarefas técnicas (quando ele liberar)
- **Corrigir o detector de TAB do F5:** a loja aberta é lida como TAB porque o painel escuro dela parece o placar. Isso inflou os "57 TABs".
- Se a V2.0 for aprovada, transformar `producao_v2_partida1.py` em um fluxo reutilizável para outras partidas.
  - Hoje os beats estão escritos à mão.
  - O caminho é o motor F5 sugerir as cenas e o Bruno marcar.
- Antes de qualquer upload:
  - testar o OAuth do YouTube (ele expirou em 11/11 e travou o envio sem aviso);
  - listar os agendados pela API.

## Notas técnicas que poupam tempo
- **HyperFrames:** a timeline do GSAP fica pausada e o render faz seek quadro a quadro, então não há callbacks. A contagem é feita com spans trocados por `tl.set`. O gradiente vai em cada letra e o contorno numa camada separada.
- **Offset Riot:** 290,2 s. Tempo de jogo + offset = tempo na gravação de 10/11 23:42.
- **Faixas do OBS:**
  - `0:a:0` é a mistura (jogo + voz);
  - `0:a:1` é só o microfone, com noise gate. Silêncio digital nessa faixa é normal e não é defeito.
- **Long-form:** `h264_nvenc -cq 19`, `loudnorm` em duas passadas para -14 LUFS (TP -1,5). Para média móvel em áudio longo use cumsum, porque `np.convolve` trava.
- **Fonte Anton:** tem `» → “ ” …` e não tem `➜ ⏩`.
- **Python:** com `python -I`, use `sys.stdout.reconfigure(encoding='utf-8')`. Patches vão como arquivo .py no scratchpad, nunca por heredoc.
- **Envio para o celular:** limite de 30 MB. O longo só abre no app do computador.
