# Investigação: série 70000 rejeitada pelo XSD

## Situação

A DPS incorporada à NFS-e emitida pelo próprio ambiente de Produção
Restrita declarou:

- versão da DPS: 1.01;
- série: 70000;
- número: 1;
- ambiente: 2.

Ao validar esse elemento contra `DPS_v1.01.xsd`, o lxml retornou:

`The value '70000' is not accepted by the pattern '^0{0,4}\d{1,5}$'.`

## Evidência importante

A DPS não foi criada manualmente pelo projeto. Ela foi produzida pelo
Emissor Web oficial e incorporada a uma NFS-e autorizada no ambiente
de Produção Restrita.

Portanto, não há base suficiente para classificar a série `70000` como
inválida.

## Hipóteses

1. O XSD publicado contém uma expressão regular incompatível com a
   semântica de regex do XML Schema.
2. O Emissor Web utiliza validação diferente da versão publicada.
3. A DPS incorporada à NFS-e não é validada novamente pelo mesmo schema
   utilizado na recepção.
4. Existe divergência entre artefatos publicados e implantados.

## Decisão provisória

- Não modificar o XSD oficial.
- Não alterar a série observada no XML.
- Manter o teste negativo documentado.
- Criar um teste diagnóstico usando uma cópia temporária do schema.
- Considerar essa divergência um risco de integração até ser confirmada
  na transmissão direta pela API.

## Impacto no produto

Nenhum bloqueio para modelagem do domínio ou construção do front-end.

A definição da estratégia de série e numeração ficará pendente até o
teste direto da API com certificado A1.
