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
