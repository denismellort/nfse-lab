# Inventário de campos da DPS

## Objetivo

Este documento relaciona:

- o campo apresentado no produto;
- o campo do modelo interno;
- a tag correspondente no XML da DPS;
- a origem da informação;
- quem pode alterar o valor;
- a situação atual da validação.

A fonte estruturada deste inventário está em:

`docs/product/dps-field-inventory.csv`

## Escopo atual

A versão inicial foi construída a partir de:

1. emissão manual realizada na Produção Restrita;
2. XML retornado pelo Sistema Nacional;
3. DANFSe da emissão;
4. XSD oficial da DPS versão 1.01;
5. tabelas oficiais de leiaute e regras.

Ela representa inicialmente este cenário:

- prestador de Florianópolis;
- optante pelo Simples Nacional;
- serviço prestado no próprio município;
- tomador pessoa física;
- operação tributável;
- ISS não retido;
- sem descontos;
- sem retenções federais;
- valor de R$ 1,00.

## Significado dos estados

### Confirmado

O campo apareceu no XML da emissão de homologação e seu comportamento
foi observado.

### Pendente

O campo existe no domínio ou na documentação, mas ainda não foi
exercitado no cenário de homologação.

### Inferido

O campo foi relacionado por análise técnica, mas ainda precisa ser
confirmado no XSD, manual ou ambiente oficial.

### Não aplicável

O campo não se aplica ao cenário atual, mas permanece documentado para
outros tipos de emissão.

## Responsabilidade pelos campos

### Configurados pelo escritório contábil

- regime tributário;
- código do serviço;
- tributação do ISS;
- retenções;
- benefício fiscal;
- regime especial;
- código NBS, quando aplicável;
- percentual efetivo do Simples Nacional.

### Configurados no cadastro da empresa

- CNPJ;
- município;
- telefone;
- e-mail;
- endereço;
- situação no Simples Nacional.

### Informados pelo empresário

- tomador;
- valor;
- competência;
- complemento permitido na descrição.

### Gerados pelo sistema

- ambiente;
- data e hora da emissão;
- série da DPS;
- número da DPS;
- identificador XML;
- versão da aplicação.

## Regra de produto

O empresário não deve editar diretamente campos fiscais.

O fluxo desejado é:

1. o contador cria um modelo de emissão;
2. o modelo fixa serviço e tributação;
3. o empresário escolhe o modelo;
4. informa tomador, valor e competência;
5. o sistema gera a DPS;
6. o motor valida a DPS;
7. o adaptador transmite para a API oficial.

## Próximas ampliações

- conferir cada caminho XML contra `DPS_v1.01.xsd`;
- relacionar regras da planilha `RN DPS_NFS-e.csv`;
- adicionar tamanho mínimo e máximo;
- adicionar enumerações oficiais;
- adicionar mensagens de erro;
- documentar tomador pessoa jurídica;
- documentar retenção de ISS;
- documentar serviço fora do município;
- documentar cancelamento e substituição.
