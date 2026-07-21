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

- Stack: Django 5.2.16 e SQLite local.
- Fundação do MVP concluída (modelos, máquina de estados de domínio, serviços).
- Login e logout por sessão concluídos, com redirecionamento por papel.
- Página inicial do cliente concluída.
- Backoffice do contador concluído (via Django Admin).
- Backoffice temporariamente restrito a superusuários com papel de contador
  (ACCOUNTANT); permissões granulares para outros funcionários ficam para
  depois.
- 72 testes locais aprovados.
- Nenhuma integração fiscal implementada.

Base de pesquisa fiscal preservada (não direciona o MVP): emissão manual em
Produção Restrita, XSDs e manual oficiais em `intel/`, certificado A1 pendente.

## Próximo marco

Implementar a jornada de solicitação do cliente: escolher um preset, preencher
apenas os campos permitidos e criar e enviar uma solicitação de emissão.

A revisão do contador (aprovar ou devolver) é uma subetapa posterior deste
mesmo MVP.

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

O projeto possui um repositório remoto no GitHub.

As instruções de sincronização, segurança e recuperação estão em:

- docs/operations/GITHUB_AND_RECOVERY.md
