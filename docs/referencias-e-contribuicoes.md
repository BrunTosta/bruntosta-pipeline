# Referências externas e contribuições

Ao revisar o pipeline, procure projetos no GitHub, GitLab, Codeberg e outros repositórios públicos que resolvam uma etapa concreta. Registre o link, a ideia aplicável, a licença ou a sua ausência, a compatibilidade e um teste pequeno com critério de sucesso. Use o YouTube como referência para as decisões de edição e os dados do BrunTosta para avaliar o resultado.

Teste integrações em uma branch própria. Quando houver uma melhoria genérica que possa ajudar outras pessoas, considere uma issue ou pull request no projeto de origem ou no repositório público [Ferramentas de Edição de Vídeo](https://github.com/BrunTosta/ferramentas-edicao-video). Use exemplos sintéticos, respeite a licença e mantenha dados do canal, gravações privadas e credenciais fora da contribuição. Solicite aprovação antes de enviar uma contribuição externa.

## Primeiro caso: League Highlights

O [League Highlights](https://github.com/Kirbyy1/League-Highlights) é um aplicativo externo que captura clipes durante partidas de LoL no Windows. O BrunTosta pode ler os MP4 e os metadados de eventos que o aplicativo exporta. O adaptador é próprio e usa apenas a biblioteca padrão do Python.

Depois da partida, aponte para a pasta de clipes configurada no aplicativo. Exemplo em PowerShell:

```powershell
python pipeline/league_highlights.py "$env:USERPROFILE\Videos\League Highlights" "saida\previa-league-highlights.html"
```

Abra o HTML no computador que contém os clipes. A prévia ordena as sugestões pela pontuação exportada, apresenta o motivo e os tempos de corte quando disponíveis e permite assistir ao MP4 para decidir o que levar à montagem. A prévia é local e deve ficar fora do Git.

O autoteste sintético da versão portátil 2.3.1 gerou um MP4 de aproximadamente dez segundos. Ainda falta verificar a detecção automática e a qualidade dos cortes em uma partida real. Compare as sugestões com a gravação completa para identificar jogadas omitidas e conferir se entrada e desfecho ficaram visíveis.
