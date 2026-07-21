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
- Política atual do backoffice: acesso somente para superusuário com papel de
  contador (ACCOUNTANT).
- 72 testes locais aprovados.
- Nenhuma integração fiscal implementada.
- Próxima prioridade: jornada de solicitação do cliente.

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
