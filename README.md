# NFS-e Lab

Produto experimental para emissão simplificada de NFS-e pelo Sistema Nacional.

## Objetivo

Criar inicialmente um emissor simples para prestadores de serviços de
Florianópolis, evoluindo posteriormente para uma plataforma utilizada
pelos clientes de um escritório contábil.

O empresário deverá emitir uma nota utilizando modelos previamente
configurados pelo contador, alterando apenas dados como:

- tomador;
- valor;
- competência;
- observação eventualmente permitida.

## Estado atual

- Empresa piloto cadastrada em Florianópolis.
- Emissão manual concluída no ambiente de Produção Restrita.
- XML e DANFSe da emissão guardados localmente.
- HARs do portal guardados apenas para estudo.
- Manual oficial, tabelas e XSDs disponíveis em `intel/`.
- Certificado digital A1 ainda pendente.
- Integração oficial com a API ainda não iniciada.

## Próximo marco

Planejar e implementar a primeira vertical slice do MVP funcional sem
integração fiscal: contador cadastra uma empresa e um preset; cliente cria uma
solicitação; contador revisa e aprova ou devolve.

## Leitura obrigatória

Um agente novo deve ler, nesta ordem:

1. `README.md`
2. `CONTEXT.md`
3. `AGENTS.md`
4. `HANDOFF.md`
5. `docs/ARCHITECTURE.md`
6. `docs/ROADMAP.md`
7. `docs/GLOSSARY.md`
8. `intel/README.md`

## Fonte de verdade

1. XSD oficial vigente.
2. Tabelas e regras oficiais.
3. Manual da API correspondente à versão do XSD.
4. Comportamento observado na Produção Restrita.
5. Bibliotecas comunitárias apenas como referência.

## Repositório remoto e recuperação

O projeto possui um repositório privado no GitHub.

As instruções de sincronização, segurança e recuperação estão em:

- docs/operations/GITHUB_AND_RECOVERY.md
