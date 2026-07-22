# NFS-e Lab

Laboratório para estudar e implementar integração com o Sistema Nacional
da Nota Fiscal de Serviço eletrônica.

## Premissas

- Município inicial: Florianópolis/SC
- Integração futura: API oficial da SEFIN Nacional
- Ambiente inicial: Produção Restrita
- Linguagem principal: Python
- Automação do portal web não será a arquitetura principal
- XSDs e documentação oficial são a fonte de verdade

## Estado atual

Implementação do MVP (sem integração fiscal):

- Subetapa interna 1 — fundação concluída (modelos, máquina de estados, serviços).
- Subetapa interna 2 — autenticação, controle de acesso e backoffice concluídos.
- Subetapas internas 3 e 4 — concluídas: cliente e contador já possuem jornadas
  próprias, server-rendered (sem SPA, sem regra de negócio em JavaScript), fora
  do Django Admin para o fluxo de solicitação/revisão. Cliente escolhe preset,
  cria e envia, acompanha lista/detalhe e corrige/reenvia solicitação
  DEVOLVIDA. Contador revisa fila, aprova ou devolve com motivo obrigatório.
- Fluxo cruzado completo (enviar → devolver com motivo → corrigir e reenviar →
  aprovar) validado por teste automatizado ponta a ponta e por navegador
  (Chrome DevTools MCP), incluindo desktop e 375px.
- Política atual do backoffice: acesso somente para superusuário com papel de
  contador (ACCOUNTANT); a mesma regra protege o Admin e a interface própria
  de revisão do contador.
- Ambiente local de demonstração reproduzível via `manage.py setup_demo`
  (idempotente; `--reset --yes` seletivo, `--reset-all --yes` com backup);
  dados fictícios, contas conhecidas e roteiro manual em `docs/LOCAL_DEMO.md`.
- 228 testes locais aprovados.
- Nenhuma integração fiscal implementada; qualquer prévia de solicitação é
  identificada como "DOCUMENTO SEM VALOR FISCAL".
- Limitações atuais: sem permissões granulares para funcionários contadores
  não superusuários; sem emissão oficial, certificado A1, cancelamento,
  substituição ou sincronização com o Sistema Nacional.
- Próximo marco: revisão final independente (Fable 5) da branch
  `feat/mvp-request-review-flow`, seguida de PR e merge para `main`.

Base de pesquisa fiscal (preservada, não direciona o MVP):

- Emissão manual concluída em Produção Restrita
- XML e DANFSe de homologação armazenados localmente
- HARs de produção e Produção Restrita armazenados localmente
- Manual da API baixado
- XSDs oficiais baixados e descompactados
- Anexos oficiais baixados
- Certificado A1 ainda pendente

## Prioridade atual

Construir e validar o MVP funcional sem integração fiscal descrito em
`docs/product/PRODUCT_VISION.md`.

A pesquisa de DPS, XSD e API permanece preservada como base para uma etapa
posterior. Ela não deve direcionar a primeira implementação do portal.
