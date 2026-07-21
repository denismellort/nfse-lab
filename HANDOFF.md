## Estado atual — Etapa 2 concluída (autenticação, acesso e backoffice)

Branch: `feat/mvp-auth-admin`. Commits desta etapa: `3a19fdc` (autenticação, controle de acesso e
backoffice) e `b84fe5a` (correções pós-revisão: backoffice superuser-only e endurecimento).
Stack: Django 5.2.16 e SQLite local. Sem migração nova nesta etapa.

Subetapas internas do MVP (Etapa 1 do roadmap):

- Subetapa 1 — fundação concluída: modelos (`accounts.User` com papel ACCOUNTANT/CLIENT,
  `companies.Company`/`ClientProfile`, `presets.Preset`, `service_requests.EmissionRequest`/
  `ReviewEvent`), máquina de estados de domínio e serviços fora das views.
- Subetapa 2 — concluída (esta entrega):
  - login e logout por sessão (logout por POST) com **redirecionamento por papel**;
  - **backoffice restrito a superusuários** com papel de contador (ACCOUNTANT) — regra única
    `can_access_backoffice` usada pelo gate do Admin e pelo roteamento; CLIENT nunca acessa o
    Admin, e ACCOUNTANT não superusuário recebe 403 controlado;
  - **criação administrativa segura de clientes**: o formulário de criação do Admin gera apenas
    CLIENT comum, forçando `role/is_staff/is_superuser` a valores seguros mesmo com POST adulterado;
  - **`ClientProfile` somente para usuário CLIENT** (formulário rejeita ACCOUNTANT; vínculo é um
    select normal filtrado);
  - página inicial do cliente (cliente sem vínculo recebe página controlada, sem 500).
- **72 testes locais aprovados**; `check`, `makemigrations --check` (sem mudanças) e `pip check` ok.
- **Validação em navegador (Chrome DevTools MCP) concluída**: entrada por papel, bloqueio do Admin
  para CLIENT e para ACCOUNTANT não superusuário, administração real pelo superusuário, formulário
  de `ClientProfile` sem contadores, logout por POST — sem erros de console/rede.

### Próxima subetapa e itens adiados

- **Próxima subetapa:** jornada de solicitação do cliente (escolher preset, preencher campos
  permitidos, criar e enviar a solicitação).
- **Subetapa seguinte:** revisão, aprovação e devolução pelo contador.
- **Adiado:** permissões granulares para funcionários contadores **não superusuários** (exige
  desenho específico para evitar elevação de privilégio).

## Pacote A — fundação compartilhada de UI (Subetapas 3/4)

Branch: `feat/mvp-request-review-flow`, criada a partir de
`64a35b2c7514cde5b232cd178191216450ba235e`.

- **Criado:** `apps/accounts/context_processors.py` (flags `nav_is_client` e
  `nav_can_backoffice`, reutilizando `can_access_backoffice`); registro em
  `portal/settings.py` (TEMPLATES); `templates/includes/status_badge.html`,
  `fiscal_disclaimer.html`, `history.html`, `form_field.html`,
  `pagination.html`; `templates/404.html`; `docs/UI_CONTRACT.md`.
- **Alterado:** `templates/base.html` (nav por papel, somente rotas
  existentes: cliente → "Início", backoffice autorizado → "Admin");
  `static/portal/base.css` (tokens e componentes da direção "Guichê fiscal
  sóbrio": badges de status, faixa `.fiscal-disclaimer`, tabelas/listas
  responsivas, formulários, botões, `.data` monospace, paginação, estado
  vazio).
- **Direção visual:** "Guichê fiscal sóbrio" (decidida pelo usuário) — ver
  `docs/UI_CONTRACT.md`.
- **Testes:** 80 testes locais aprovados (72 preexistentes + 8 novos:
  context processor por papel, navegação sem link indevido, 404 customizado).
  `check`, `makemigrations --check` (sem mudanças) e `pip check` ok.
- **Sem mudança de domínio, modelo ou migração nesta entrega.**
- **Próximo passo:** Pacote B — jornada de solicitação do cliente.

## Validação estrutural da DPS

- Resultado: NÃO VALIDADA contra o DPS_v1.01.xsd
- XML analisado: intel\samples\xml\42054072200000000000000000000000000126078073261337.xml
- XSD utilizado: intel\official\xsd\v1.01\Schemas\1.01\DPS_v1.01.xsd
- Quantidade de erros: 1
- Relatório: docs/validation/DPS_SAMPLE_VALIDATION.md
- Resultado estruturado: docs/validation/dps-sample-validation.json

## Conclusão da investigação da série da DPS

A DPS de homologação falhou no XSD oficial apenas no pattern da série
`70000`.

Foi executado um teste diagnóstico com uma cópia derivada do schema,
removendo exclusivamente as âncoras `^` e `$` do pattern.

Resultado:

- DPS validada;
- nenhum outro erro estrutural;
- XSD oficial mantido intacto;
- decisão registrada no ADR 0001.

A integração deverá manter validação oficial e validação diagnóstica
como verificações separadas.

## GitHub e recuperação

- Repositório criado: denismellort/nfse-lab.
- Branch principal alterada de master para main.
- Remote origin configurado por HTTPS.
- Autenticação realizada com GitHub CLI.
- Commits anteriores reatribuídos ao endereço noreply correto antes do primeiro push.
- Branch local temporária backup/pre-github-email-rewrite preservada para segurança.
- Dependências Python registradas em requirements-dev.txt.
- Processo de sincronização e recuperação documentado em docs/operations/GITHUB_AND_RECOVERY.md.
- Arquivos sensíveis continuam excluídos pelo .gitignore.

## Prioridade de produto

A prioridade atual é o MVP funcional sem integração fiscal:

- contador cadastra empresas e presets;
- cliente cria solicitação com poucos campos editáveis;
- contador revisa, aprova ou devolve;
- ambos consultam histórico;
- qualquer prévia é identificada como sem valor fiscal.

A geração de DPS e a integração oficial foram preservadas como pesquisa para
uma etapa posterior e não devem desviar a primeira implementação.

## Higienização do repositório

Dados pessoais usados no inventário e em referências ao XML de homologação
foram substituídos por exemplos fictícios em todo o histórico Git.

Os arquivos reais permanecem somente nas pastas locais ignoradas.

## Arquivo histórico da conversa

- O export completo da conversa foi armazenado localmente em private/chat-exports/.
- A pasta private/ está ignorada pelo Git.
- Hash, finalidade e política de uso foram registrados em docs/history/CONVERSATION_ARCHIVE.md.
- Agentes devem usar os documentos canônicos e não carregar o export integral por padrão.
