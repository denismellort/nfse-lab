# Instruções para agentes de desenvolvimento

## Leitura inicial

Antes de propor ou alterar código, leia:

1. `README.md`
2. `docs/product/PRODUCT_VISION.md`
3. `CONTEXT.md`
4. `HANDOFF.md`
5. `docs/ROADMAP.md`, se existir
6. `docs/ARCHITECTURE.md`, se existir
7. documentação relevante em `intel/`

Não carregue toda a pasta `intel/` sem necessidade. Leia somente os arquivos
relevantes para a tarefa atual.

## Prioridade atual

Construir o MVP funcional sem integração fiscal:

- login de contador e cliente;
- cadastro de empresas;
- presets por empresa;
- campos editáveis controlados;
- solicitação de emissão;
- aprovação ou devolução;
- histórico de solicitações.

Não implementar API da NFS-e, certificado A1, Selenium, cancelamento,
substituição ou sincronização externa sem uma decisão explícita.

## Princípios técnicos

- Preferir monólito modular.
- Preferir solução simples e legível a abstrações prematuras.
- Separar interface, domínio e integrações externas.
- A interface não deve conhecer XML ou detalhes da API fiscal.
- Usar tipos claros, validação de entrada e testes para regras importantes.
- Não inventar regras fiscais.
- Não alterar XSDs oficiais.
- Não versionar senhas, certificados, cookies, tokens ou dados pessoais.
- Exemplos versionados devem usar nomes fictícios, documentos zerados e
  domínios `example.invalid`.
- Antes de criar integração fiscal, pesquisar bibliotecas existentes e
  documentar a decisão build-versus-reuse.

## Forma de trabalhar

- Trabalhar em uma tarefa pequena por vez.
- Antes de editar, explicar o plano e os arquivos que serão alterados.
- Depois de editar, executar testes e linters aplicáveis.
- Mostrar um resumo do diff.
- Atualizar `HANDOFF.md` quando houver mudança relevante.
- Não fazer `git push`, force push, merge, rebase destrutivo ou exclusão de
  branch sem autorização explícita.
- Não criar commit antes da revisão do usuário, salvo instrução explícita.
- Commits devem ser pequenos, objetivos e descrever uma única intenção.

## Critério de conclusão

Uma tarefa só está concluída quando:

- o comportamento solicitado existe;
- os testes relevantes passam;
- não há segredos ou dados pessoais no diff;
- a documentação necessária foi atualizada;
- o próximo passo está registrado.
