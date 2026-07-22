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
- Backoffice do contador concluído (via Django Admin), restrito a
  superusuários com papel de contador (ACCOUNTANT); permissões granulares
  para outros funcionários ficam para depois.
- Jornada completa do cliente (server-rendered, fora do Django Admin): entra
  no portal, escolhe um preset ativo da própria empresa, preenche somente os
  campos liberados, cria e envia a solicitação, acompanha lista e detalhe, e
  corrige e reenvia uma solicitação devolvida.
- Jornada completa do contador (também fora do Django Admin): fila de
  solicitações aguardando revisão (com filtro por empresa), detalhe com
  histórico, aprovação e devolução com motivo obrigatório.
- Fluxo cruzado (cliente envia → contador devolve → cliente corrige e reenvia
  → contador aprova) validado por teste automatizado ponta a ponta e por
  navegador, em desktop e em telas pequenas (375px).
- Toda prévia de solicitação exibe a faixa **"DOCUMENTO SEM VALOR FISCAL"**:
  não há emissão oficial, certificado digital ou integração com o Sistema
  Nacional nesta fase.
- 198 testes locais aprovados.

Base de pesquisa fiscal preservada (não direciona o MVP): emissão manual em
Produção Restrita, XSDs e manual oficiais em `intel/`, certificado A1 pendente.

## Início rápido local (demonstração)

Para explorar o MVP no navegador com dados fictícios prontos, a partir de um
terminal novo na raiz do repositório:

```
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py setup_demo --reset --yes
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Deixe o terminal do `runserver` aberto e abra `http://127.0.0.1:8000/`. O
comando `setup_demo` imprime as contas, a senha de demonstração e as URLs
úteis. O passo a passo completo, o roteiro de teste manual e a solução de
problemas estão em [`docs/LOCAL_DEMO.md`](docs/LOCAL_DEMO.md).

> Ambiente **local e fictício**: sem integração fiscal, toda prévia é
> “DOCUMENTO SEM VALOR FISCAL”; as senhas são de demonstração e não devem ser
> reutilizadas.

## Como executar os testes

```
.venv\Scripts\python.exe manage.py test
```

## Próximo marco

Revisão final independente da branch de implementação, seguida de correções
pontuais se necessário e, só então, integração à branch principal. A
integração fiscal (DPS, XSD, certificado, API oficial) permanece pesquisa
preservada e não está agendada para este marco.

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
