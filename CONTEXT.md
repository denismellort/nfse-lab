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

## Próximo objetivo técnico

Gerar em Python uma DPS equivalente à DPS emitida manualmente,
validá-la contra os XSDs oficiais e preparar o adaptador da API.
