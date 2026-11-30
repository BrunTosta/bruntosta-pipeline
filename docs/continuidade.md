# Passagem entre assistentes

O GitHub guarda o estado compartilhado do BrunTosta. A branch principal contém as mudanças integradas. Pull requests mostram o trabalho em revisão, e issues registram pendências. A ficha de cada produção mostra o estado dos vídeos e a próxima ação de publicação.

## Ao iniciar

1. Abra o repositório privado e consulte a versão atual da branch principal.
2. Leia o README, as instruções do projeto e a ficha da produção em pauta. Confira issues e pull requests em andamento antes de começar uma mudança.
3. Se estiver usando uma cópia importada ou um anexo, peça uma versão atual da branch ou do diff. Indique qual versão conseguiu consultar.

## Ao encerrar

1. Registre a mudança, o motivo, os testes executados e o que ainda falta no pull request ou na issue.
2. Atualize a ficha da produção quando mudar a revisão, aprovação ou localização dos arquivos.
3. Inclua a próxima ação e um link para o trabalho. Use o guia de restauração para registrar mudanças de instalação, dependências e configuração.

## Ao trabalhar em paralelo

1. Combine um responsável por tarefa na issue ou no pull request. Se duas tarefas precisarem mexer no mesmo trecho, combine a ordem de integração.
2. Use uma branch por tarefa. No mesmo computador, use um clone ou worktree separado para cada assistente que edita, com pastas de render separadas para evitar sobrescrever arquivos.
3. Envie as mudanças pela branch da tarefa e abra um pull request. Antes da integração, compare com a versão atual da `main` e rode os testes relevantes. Combine quem fará a integração.
4. Se houver conflito, o responsável pela tarefa atualiza a própria branch com a `main`, revisa as duas alterações e repete os testes. Se a intenção de uma delas ficar ambígua, peça revisão no pull request antes de integrar. Preserve as mudanças dos demais e evite sobrescrever o histórico remoto.

## Ao trocar de computador

Clone o repositório e siga o [guia de restauração](restauracao.md). Recupere as mídias e os materiais licenciados com os caminhos anotados nas fichas. Configure o acesso às integrações usando o gerenciador de senhas.

No Gemini web, importe a branch para obter uma cópia para revisão. Se o acesso direto estiver indisponível, anexe a documentação e o diff atuais e leve o feedback ao pull request.
