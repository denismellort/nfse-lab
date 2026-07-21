# Fluxo simples de desenvolvimento

## Início de uma sessão

```powershell
git status
git log -5 --oneline
```

Leia `HANDOFF.md` e escolha uma tarefa pequena.

## Durante a tarefa

1. Defina o resultado esperado.
2. Liste os arquivos que serão alterados.
3. Implemente a menor solução suficiente.
4. Execute os testes relevantes.
5. Revise o diff.

```powershell
git diff
git status
```

## Encerramento

Atualize `HANDOFF.md` com:

- tarefa realizada;
- decisões;
- arquivos alterados;
- testes executados;
- limitações;
- próximo passo.

Depois:

```powershell
git add -p
git diff --cached
git commit -m "tipo: descrição objetiva"
git push
```

O `git push` deve ser feito somente após revisão humana.

## Tipos de commit sugeridos

- `feat:` nova funcionalidade
- `fix:` correção
- `test:` testes
- `docs:` documentação
- `refactor:` mudança interna sem alterar comportamento
- `chore:` manutenção do projeto

## Regras de segurança

- Nunca adicionar `.env`, `.pfx`, `.p12`, chaves, cookies ou tokens.
- Nunca executar `git push --force`.
- Nunca apagar histórico para corrigir um erro simples.
- Antes de mudanças grandes, criar um commit de checkpoint.
