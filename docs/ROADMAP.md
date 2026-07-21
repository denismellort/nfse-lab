# Roadmap

## Etapa 0 — Base técnica e pesquisa

Estado: concluída para o início do produto.

- documentação oficial coletada;
- XSDs preservados;
- amostra de Produção Restrita estudada;
- inventário inicial da DPS;
- divergência da série `70000` documentada;
- repositório Git e GitHub configurados;
- instruções para agentes criadas.

## Etapa 1 — MVP funcional sem integração fiscal

Estado: prioridade atual.

Entregar uma aplicação demonstrável com:

- login de contador e cliente;
- cadastro de empresas;
- criação de presets por empresa;
- definição dos campos editáveis;
- solicitação criada pelo cliente;
- revisão, aprovação ou devolução pelo contador;
- histórico das solicitações;
- prévia claramente marcada como sem valor fiscal.

Critério de validação: o contador entende o fluxo e um cliente leigo consegue
criar uma solicitação rapidamente, sem editar regras fiscais.

### Progresso da Etapa 1

A implementação desta Etapa 1 do roadmap é organizada em subetapas internas
(as "Etapa interna 1" e "Etapa interna 2" citadas em `HANDOFF.md`/`CONTEXT.md`
são justamente essas subetapas de implementação — não novas etapas de produto).

Concluído:

- fundação Django (modelos, máquina de estados, serviços);
- autenticação e controle de acesso (login/logout, redirecionamento por papel;
  backoffice temporariamente restrito a superusuários ACCOUNTANT);
- backoffice inicial do contador (via Django Admin).

Próximo:

- solicitação criada pelo cliente (escolher preset, preencher campos
  permitidos, criar e enviar).

Posterior, ainda dentro deste MVP:

- revisão, aprovação e devolução pelo contador;
- histórico visual das solicitações;
- prévia claramente marcada como sem valor fiscal.

## Etapa 2 — Persistência e conveniência

Somente após validar a Etapa 1:

- banco de dados definitivo;
- clientes recorrentes;
- busca por CPF ou CNPJ;
- preenchimento assistido;
- permissões adicionais;
- melhoria do dashboard.

## Etapa 3 — Pesquisa build-versus-reuse

Avaliar API oficial e soluções existentes, incluindo inicialmente:

- akretion/nfelib;
- fm-s/open-nfse;
- outras bibliotecas ativas encontradas na pesquisa.

Registrar licença, manutenção, testes, aderência ao leiaute e custo de
integração antes de decidir.

## Etapa 4 — Integração fiscal

Somente após as etapas anteriores:

- certificado A1;
- emissão oficial;
- consulta e reconciliação;
- separação entre notas emitidas pelo portal e externamente;
- cancelamento, substituição e eventos;
- observabilidade e segurança operacional.
