# Validação da DPS de homologação

**Resultado:** NÃO VALIDADA

## Artefatos

- XML: `intel\samples\xml\42054072200000000000000000000000000126078073261337.xml`
- SHA-256 do XML: `5092a047f74388b48d25f78a2cbd8f592aae8cdf47f149e5212061942e9b1bac`
- XSD: `intel\official\xsd\v1.01\Schemas\1.01\DPS_v1.01.xsd`
- SHA-256 do XSD: `fe45e5250a48e519aba89fc6a472863b8e602ed957778fb64692804933a00d0c`
- Versão declarada da DPS: `1.01`

## DPS examinada

- Ambiente: `2`
- Série: `70000`
- Número: `1`
- Competência: `2026-07-20`

## Interpretação

A DPS incorporada à NFS-e não foi aceita diretamente pelo schema selecionado.

Isso pode indicar divergência de versão, exigência adicional do schema, diferença entre a DPS transmitida e a DPS incorporada à NFS-e, ou erro estrutural que deve ser investigado.

## Erros do validador

### Erro 1

- Linha: `1`
- Coluna: `0`
- Nível: `ERROR`
- Tipo: `SCHEMAV_CVC_PATTERN_VALID`
- Mensagem: Element '{http://www.sped.fazenda.gov.br/nfse}serie': [facet 'pattern'] The value '70000' is not accepted by the pattern '^0{0,4}\d{1,5}$'.

## Observações

- O XML original não é alterado.
- Apenas o elemento `DPS` incorporado à NFS-e é validado.
- A validação utiliza o XSD oficial armazenado na workspace.
- O resultado JSON permite processamento automatizado futuro.
