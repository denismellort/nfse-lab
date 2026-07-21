# ADR 0001 — Compatibilidade do pattern da série da DPS

## Status

Aceito provisoriamente.

## Contexto

A DPS produzida pelo Emissor Web no ambiente de Produção Restrita
contém a série `70000`.

Ao validar a DPS incorporada à NFS-e contra o schema oficial
`DPS_v1.01.xsd`, o lxml rejeitou exclusivamente o campo `serie`.

Pattern original:

^0{0,4}\d{1,5}$

Foi criado um schema derivado, sem modificar o original, usando:

0{0,4}\d{1,5}

Com essa alteração isolada, a DPS foi validada sem nenhum outro erro.

## Decisão

O projeto manterá duas modalidades de validação.

### Validação oficial

- Utiliza o XSD original sem alterações.
- Preserva e documenta divergências.
- Atualmente rejeita a série `70000`.

### Validação diagnóstica

- Utiliza uma cópia derivada do XSD.
- Remove exclusivamente as âncoras do pattern da série.
- Permite verificar as demais restrições estruturais.
- Não substitui a resposta da API oficial.

A resposta da API da SEFIN Nacional será considerada a autoridade final
sobre a aceitação da DPS.

## Consequências

- Os XSDs oficiais nunca serão modificados diretamente.
- Schemas derivados ficarão em `intel/derived/xsd`.
- Toda adaptação deverá ser automatizada e documentada.
- A série usada pela integração própria não será definida apenas com
  base na série `70000` do Emissor Web.
- Série e numeração serão confirmadas pela API quando o A1 estiver
  disponível.

## Evidências

- `docs/validation/DPS_SAMPLE_VALIDATION.md`
- `docs/validation/DPS_COMPAT_VALIDATION.md`
- `docs/validation/SERIE_70000_XSD_INVESTIGATION.md`
- `scripts/validate_sample_dps.py`
- `scripts/validate_sample_dps_compat.py`
