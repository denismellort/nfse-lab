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

## Pacote B — jornada de solicitação do cliente (Subetapa 3, concluída)

Branch: `feat/mvp-request-review-flow`.

- **Modelo endurecido:** `EmissionRequest` ganhou `company` (FK própria e estável para
  `Company`, `PROTECT`, definida só pelo servidor a partir de `preset.company` na criação —
  nunca vem de formulário, nunca é reescrita) e snapshot completo do preset na criação
  (`preset_name`, `service_description`, `allow_edit_valor_snapshot`,
  `allow_edit_complemento_snapshot`). A antiga `@property company` (derivada em tempo real de
  `preset.company`) foi removida.
- **Migração `service_requests.0002_company_and_preset_snapshot`** (única, 3 passos no mesmo
  arquivo: `AddField` nulo → `RunPython` de backfill a partir do preset de cada linha →
  `AlterField` para obrigatório sem default). Teste dedicado com `MigrationExecutor` cobre o
  backfill e o estado final.
- **Domínio e serviços:** `domain.py` ganhou `EDITABLE_STATUSES`, `can_edit()`,
  `InactivePreset` e `InactiveCompany`. `services.py` ganhou `create_and_submit()` (cria e
  envia numa única transação, grava `company` e o snapshot, impõe valor/complemento
  bloqueados) e `update_and_resubmit()` (corrige e reenvia usando as flags **snapshot**, não as
  atuais do preset). `apply_transition` agora limpa `review_note` ao reenviar, preservando o
  motivo anterior no `ReviewEvent` RETURNED. Defesa em profundidade: os dois serviços rejeitam
  preset/empresa inativos mesmo chamados diretamente, sem depender do filtro das views.
- **Admin:** `EmissionRequestAdmin` agora é efetivamente somente leitura
  (`has_add/change/delete_permission=False`, todos os campos readonly, visualização normal
  preservada). `PresetAdmin.company` fica somente leitura após a criação do preset.
- **Fluxo do cliente:** `apps/service_requests/{forms,views_client,urls_client}.py` novos;
  `ClientCompanyMixin` extraído em `apps/accounts/access.py` (reutiliza
  `RoleRequiredMixin.check_role`, resolve a empresa e trata cliente sem `ClientProfile`).
  Rotas: `client_home`, `client_request_list`, `client_preset_choice`,
  `client_request_create`, `client_request_detail`, `client_request_fix`. `ClientHomeView`
  migrou de `apps/accounts/views.py` para `views_client.py` (nome de rota inalterado) e ganhou
  as 5 solicitações mais recentes.
- **Templates novos:** `templates/service_requests/client_{request_list,preset_choice,
  request_create,request_detail,request_fix}.html`; `templates/accounts/client_home.html`
  atualizado. Nav do cliente ganhou "Minhas solicitações".
- **Adendo visual:** token `--focus-inverse` (branco) aplicado só ao foco de links/botões do
  header verde, mantendo o foco verde no restante da página.
- **Correção durante a validação Chrome:** o widget de `competencia` não pré-carregava o valor
  ao corrigir uma solicitação DEVOLVIDA porque o Django formata a data em pt-BR (`d/m/Y`),
  incompatível com o `value` exigido por `input type="date"` (ISO). Corrigido fixando
  `format="%Y-%m-%d"` no widget em `forms.py`.
- **Testes:** 135 testes locais aprovados (80 preexistentes + 55 novos: migração 0002,
  isolamento por empresa, adulteração de POST, estados/snapshot, estabilidade da FK `company`
  sob edição/movimentação do preset, empresa inativa, Admin somente leitura, defesa em
  profundidade dos serviços, CSRF real nos dois endpoints mutáveis do cliente). `check`,
  `makemigrations --check` (sem mudanças), `migrate` e `pip check` ok.
- **Validação Chrome DevTools MCP concluída** (desktop e 375px): login cliente, home com
  recentes e CTA, escolha de preset, valor bloqueado como texto estático, erros de formulário
  (tomador vazio, valor 0), envio válido, lista, detalhe com faixa e histórico, solicitação de
  outra empresa por URL → 404, preset de outra empresa por URL → 404, correção de DEVOLVIDA com
  `review_note` limpo e motivo preservado no histórico, empresa inativa (lista/detalhe visíveis,
  criação e correção bloqueadas), foco branco visível no header por teclado, Admin somente
  inspeção (Preset.company readonly após criação) — sem erros de console nem de rede.
- **Sem alteração na interface do contador; Pacote C não iniciado.**
- **Próximo passo:** Pacote C — jornada de revisão do contador (fila, detalhe, aprovar/devolver
  fora do Django Admin).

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
