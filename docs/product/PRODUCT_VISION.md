# Visão do produto

## Problema

O escritório contábil atende mais de 150 empresas prestadoras de serviço.
Hoje, a equipe do escritório frequentemente intermedeia a emissão de NFS-e
porque parte dos clientes tem pouca familiaridade com informática ou pode
preencher campos fiscais incorretamente.

## Produto

Um portal web simplificado e controlado de emissão de NFS-e, com dois perfis:

### Contador

- cadastra empresas e usuários;
- cria presets de emissão por empresa;
- define quais campos o cliente pode editar;
- revisa solicitações;
- acompanha o histórico.

### Cliente da empresa

- entra com login e senha;
- escolhe um preset;
- informa apenas os dados variáveis permitidos;
- envia uma solicitação;
- acompanha o resultado.

## Primeiro MVP

O primeiro marco é um **MVP funcional sem integração fiscal**.

Fluxo mínimo:

1. contador cadastra uma empresa;
2. contador cria um usuário da empresa;
3. contador cria um preset;
4. cliente entra no portal;
5. cliente escolhe o preset;
6. cliente informa tomador, valor e competência;
7. cliente envia uma solicitação de emissão;
8. contador revisa e aprova ou devolve para correção;
9. ambos visualizam o histórico e os estados.

Nesta fase não haverá:

- emissão oficial;
- certificado digital;
- Selenium;
- integração com a API nacional;
- cancelamento ou substituição;
- múltiplos níveis avançados de permissão;
- sincronização de notas externas.

A aplicação pode gerar apenas uma prévia sem valor fiscal.

## Princípio de experiência

Um cliente leigo deve criar uma solicitação de nota em menos de 30 segundos,
sem editar diretamente campos fiscais.

## Presets

O contador configura os campos fiscais e recorrentes. O cliente altera apenas
o que for explicitamente autorizado, como:

- tomador;
- valor;
- competência;
- complemento controlado da descrição.

## Entidades conceituais iniciais

- Escritório contábil
- Usuário
- Empresa
- Preset de emissão
- Solicitação de emissão
- Revisão/aprovação
- Documento fiscal oficial, somente no futuro

## Evolução posterior

Depois da validação do MVP com o contador:

1. implementar persistência e clientes recorrentes;
2. estudar integração fiscal;
3. comparar API direta com bibliotecas mantidas pela comunidade;
4. integrar certificado A1;
5. sincronizar documentos oficiais;
6. reconciliar notas emitidas pelo portal e notas emitidas fora dele;
7. adicionar cancelamento, substituição e análises.

## Fonte da verdade futura

O banco local registra solicitações e vínculos, mas o Sistema Nacional será a
fonte da verdade sobre as NFS-e efetivamente emitidas.

O dashboard futuro deverá distinguir:

- solicitações locais;
- notas emitidas por este produto;
- notas emitidas diretamente no Sistema Nacional;
- vínculo entre uma solicitação e o documento fiscal oficial correspondente.

## Build versus reuse

Antes de implementar o protocolo fiscal do zero, pesquisar soluções existentes
e avaliar:

- aderência à versão oficial vigente;
- frequência de manutenção;
- cobertura de testes;
- licença;
- suporte a assinatura, mTLS, emissão, consulta, eventos e cancelamento;
- compatibilidade com a arquitetura do produto.

Referências iniciais ainda não aprovadas:

- akretion/nfelib
- fm-s/open-nfse

A pesquisa de reutilização não deve atrasar o primeiro MVP, pois a integração
fiscal ficará atrás de uma interface abstrata.
