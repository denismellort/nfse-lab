## Ambiente local de demonstração (setup_demo) — concluído

Branch: `feat/mvp-request-review-flow`. Sexto commit sobre `main` (proposto:
`feat: add reproducible local demo environment`). **Sem migração, sem campo
novo, sem dependência nova, sem alteração de domínio/serviços/integração
fiscal.**

- **Comando novo** `apps/service_requests/management/commands/setup_demo.py` +
  catálogo declarativo `_demo_catalog.py` (só dados). Cria um ambiente local
  determinístico: 3 empresas (Aurora/Horizonte ativas, Estação inativa), 6
  presets (inclui um inativo), 6 contas de demonstração e **18 solicitações** (3
  AGUARDANDO_REVISAO, 5 DEVOLVIDAS, 10 APROVADAS; 12 na Aurora para exercitar a
  paginação do cliente; 2 históricas na empresa inativa). Todas as solicitações
  nascem pelos **serviços de domínio** (`create_and_submit`/`return_for_fix`/
  `update_and_resubmit`/`approve`), com histórico e atores coerentes.
- **Contas** (senha default `senha-demo-nfse`, sobrescrevível por
  `--password`/`NFSE_DEMO_PASSWORD`): `contador.demo` (superusuário ACCOUNTANT),
  `assistente.demo` (ACCOUNTANT sem backoffice → 403 controlado), `cliente.aurora`,
  `cliente.horizonte`, `cliente.estacao` (empresa inativa), `cliente.semempresa`
  (sem `ClientProfile`). Nenhum superusuário CLIENT (o modelo proíbe).
- **Modos:** `setup_demo` (idempotente, não destrutivo; senha das contas demo
  redefinida em toda execução; solicitação alterada manualmente é reportada como
  "modificada pelo uso manual", nunca revertida); `--reset --yes` (remoção
  seletiva dos dados demo + resíduos legados conhecidos por igualdade exata,
  impressos antes; preserva dados não-demo); `--reset-all --yes` (limpeza total
  local com backup seguro via `sqlite3.Connection.backup`, só em DEBUG+SQLite e
  caminho exatamente `BASE_DIR/db.sqlite3`). `--reset` e `--reset-all` são
  mutuamente exclusivos; ambos exigem `--yes`.
- **Idempotência por solicitação** via chave natural
  `(company, preset, tomador, competencia)` — apagar um cenário e reexecutar
  recria só ele; a empresa inativa é reativada temporariamente e restaurada a
  `active=False` num bloco seguro.
- **Segurança:** guardas DEBUG + SQLite; `db.sqlite3` e `db.sqlite3.bak*`
  ignorados pelo Git; senha demo fictícia/pública/local, hasheada, nunca em texto
  puro. Lista de legados consolidada por inventário somente leitura do banco.
- **Arquivos:** novos `management/…/{__init__.py,setup_demo.py,_demo_catalog.py}`,
  `apps/service_requests/tests_demo_command.py` (30 testes), `docs/LOCAL_DEMO.md`
  (guia + roteiro manual + troubleshooting), `scripts/start_demo.ps1`
  (orquestrador fino: `-Reset`/`-ResetAll`/`-Port`/`-Password`); alterados
  `.gitignore`, `README.md` (Início rápido local), este `HANDOFF.md`.
- **Testes:** 228 locais aprovados (198 preexistentes + 30 novos). `check`,
  `makemigrations --check` (sem mudanças), `pip check` ok.
- **Próximo passo:** validação manual em navegador (desktop e 375px) e, na
  sequência, PR/merge para `main` — sem commit/push nesta sessão até revisão.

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

## Pacote C — jornada de revisão do contador (Subetapa 4, concluída)

Branch: `feat/mvp-request-review-flow`.

- **Interface própria do contador, fora do Django Admin**, protegida por
  `apps.accounts.access.BackofficeRequiredMixin` (delega a `can_access_backoffice`, sem duplicar a
  regra): anônimo → login com `next`; CLIENT e ACCOUNTANT não superusuário → 403.
- **Rotas** (`apps/service_requests/{views_review,urls_review}.py`, incluídas em `portal/urls.py`):
  `revisao/` (`review_queue`), `revisao/<pk>/` (`review_detail`), `revisao/<pk>/aprovar/`
  (`review_approve`, POST-only, GET → 405) e `revisao/<pk>/devolver/` (`review_return`, POST-only,
  GET → 405). Nomes e caminhos seguem o plano mestre (§§11, 30), que prevalece sobre a nomenclatura
  alternativa sugerida no prompt da sessão.
- **Fila**: mostra somente `AGUARDANDO_REVISAO`, ordenada da mais antiga para a mais nova
  (`select_related("company")`), com filtro por empresa (`?empresa=<id>`, valor não numérico é
  ignorado com fallback ao default — nunca 500) e paginação de 10 preservando o filtro entre
  páginas. A fila é deliberadamente uma lista de trabalho pendente, não um navegador de status: não
  existe filtro para ver DEVOLVIDA/APROVADA/RASCUNHO na fila (decisão explícita desta sessão, que
  restringe o filtro de status mais permissivo esboçado no plano mestre).
- **Detalhe**: consultável em qualquer estado (empresa via FK própria, snapshot do preset, valor,
  histórico completo, faixa "DOCUMENTO SEM VALOR FISCAL"); os botões Aprovar/Devolver só aparecem
  quando o estado atual é `AGUARDANDO_REVISAO` — nos demais estados, mensagem controlada e nenhuma
  ação.
- **Aprovação e devolução**: releitura com `select_for_update()` dentro de `transaction.atomic()`,
  chamando exclusivamente `services.approve`/`services.return_for_fix` (nenhuma view escreve
  `status` ou cria `ReviewEvent` diretamente); `InvalidTransition`/`MissingReviewNote` capturadas →
  mensagem + redirect, nunca 500, nunca evento parcial. Devolução exige motivo obrigatório
  (`apps/service_requests/forms_review.py`, strip + não vazio). Ações repetidas (dupla aprovação,
  devolução pós-aprovação e vice-versa) são rejeitadas de forma controlada, sem evento duplicado.
- **CSRF real** nos dois endpoints com `Client(enforce_csrf_checks=True)`.
- **Formatação monetária pt-BR compartilhada**: filtro de template `brl`
  (`apps/service_requests/templatetags/service_request_extras.py`), sempre a partir de `Decimal`
  (nunca `float`); aplicado nas telas do cliente já existentes (`client_home` não exibia valor;
  `client_request_list`, `client_request_detail`, `client_request_create`, `client_request_fix`) e
  nas novas telas do contador (fila e detalhe). Documentado em `docs/UI_CONTRACT.md`.
- **Navegação**: "Fila de revisão" adicionada à nav do backoffice em `templates/base.html`, antes
  de "Admin"; nav do cliente inalterada.
- **Templates novos**: `templates/service_requests/{review_queue,review_detail}.html`, na direção
  "Guichê fiscal sóbrio" (badge, faixa fiscal, histórico e formulário reaproveitados dos includes
  existentes); `templates/includes/pagination.html` ganhou o parâmetro opcional `extra_query` para
  preservar filtros ao paginar (compatível com o uso existente do cliente, que não o informa).
- **Testes**: 188 testes locais aprovados (135 preexistentes + 53 novos: acesso ao backoffice em
  toda rota do contador, fila com filtro e paginação, detalhe com snapshot/histórico/ausência de
  ações fora de `AGUARDANDO_REVISAO`, aprovação e devolução válidas e repetidas, estado obsoleto
  cruzado, CSRF real nos dois endpoints, filtro do formatter `brl` e uso nas telas do cliente e do
  contador). `check`, `makemigrations --check` (sem mudanças), `migrate` e `pip check` ok.
- **Validação Chrome DevTools MCP concluída** (desktop e 375px): login do contador superusuário,
  nav com "Fila de revisão" e "Admin", fila filtrada por empresa, detalhe com faixa/snapshot/
  histórico e valor em pt-BR, devolução sem motivo (erro controlado, sem mudança de estado) e com
  motivo (DEVOLVIDA, `review_note`, evento com ator e motivo, saída da fila), aprovação (APROVADA,
  evento com ator, saída da fila), repetição da aprovação via requisição direta (sem 500, sem
  evento duplicado), GET no endpoint de aprovar (405, estado inalterado), CLIENT e ACCOUNTANT não
  superusuário bloqueados na fila (403, sem link de nav), foco de teclado visível, layout em lista
  empilhada a 375px — sem erros de console nem falha de rede.
- **Nenhuma migração nova; nenhuma dependência nova; Admin intocado.**
- **Próximo passo:** Pacote D — fluxo cruzado completo, revisão de acessibilidade/responsividade e
  consolidação final da documentação.

## Pacote D — integração, fluxo completo e fechamento (Subetapas 3 e 4, concluídas)

Branch: `feat/mvp-request-review-flow`.

**Subetapas 3 e 4 do MVP concluídas.** Resumo combinado dos Pacotes A–D:

- **Pacote A** — fundação visual compartilhada ("Guichê fiscal sóbrio"): tokens, componentes
  (badge, faixa fiscal, histórico, campo de formulário, paginação), nav por papel via context
  processor, `docs/UI_CONTRACT.md`.
- **Pacote B** — jornada completa do cliente: escolher preset ativo de empresa ativa, criar e
  enviar (`create_and_submit`, atômico), listar, detalhar, corrigir e reenviar solicitação
  DEVOLVIDA (`update_and_resubmit`, atômico, usando as flags **snapshot**). `EmissionRequest`
  ganhou FK própria e estável `company` e snapshot completo do preset (`preset_name`,
  `service_description`, `allow_edit_valor_snapshot`, `allow_edit_complemento_snapshot`),
  gravados exclusivamente pelo servidor na criação — migração única `0002`.
- **Pacote C** — jornada completa do contador, fora do Django Admin: fila (`AGUARDANDO_REVISAO`,
  mais antiga primeiro, filtro por empresa), detalhe, aprovar/devolver (POST + CSRF,
  `select_for_update`, motivo obrigatório na devolução), protegidos por
  `BackofficeRequiredMixin`.
- **Pacote D (esta entrega)** — fechamento:
  - **Teste E2E do fluxo cruzado** (`apps/service_requests/tests_end_to_end.py`,
    `CrossFlowEndToEndTests`): usa exclusivamente rotas reais do Django test client — login/logout
    por POST, criação, devolução, correção/reenvio e aprovação. Confirma a sequência final exata
    de eventos **SUBMITTED → RETURNED → SUBMITTED → APPROVED**, atores corretos em cada evento,
    `review_note` limpo após o reenvio com o motivo anterior preservado no evento RETURNED,
    `company`/`preset`/snapshot inalterados do início ao fim, GET não altera estado nos endpoints
    de ação, e repetição da aprovação tratada de forma controlada sem quinto evento.
  - **Adendo 1 — limite do motivo da devolução:** `ReturnForFixForm.motivo` ganhou
    `max_length=2000` (sem migração; o modelo não impõe limite). O textarea renderiza
    `maxlength="2000"` automaticamente (comportamento padrão do `CharField` do Django). Seis
    testes novos em `tests_review_views.py` (`ReturnMotivoLengthTests`): 2000 caracteres válido,
    2001 rejeitado, rejeição não altera status/`review_note`/não cria `ReviewEvent`, textarea
    comunica o limite.
  - **Adendo 2 — detalhe do contador só por snapshot:** `review_detail.html` deixou de exibir o
    "nome atual do preset" quando divergia do snapshot; `ReviewDetailView.get_queryset` removeu o
    `select_related("preset")`, que ficou sem uso. Teste novo
    (`test_detail_shows_only_preset_snapshot_not_current_preset`) prova que, após editar
    nome/descrição do preset, o detalhe continua mostrando exclusivamente os valores gravados na
    criação da solicitação.
  - **Adendo 3 — documentação de navegação e backoffice:** `docs/UI_CONTRACT.md` corrigido para
    descrever a navegação real (cliente: Início + Minhas solicitações; backoffice: Fila de
    revisão + Admin) em vez do estado do Pacote A; docstring de
    `apps.accounts.access.can_access_backoffice` atualizada para registrar que a função protege
    três pontos (Django Admin, interface própria de revisão do contador, roteamento por papel),
    sem alterar a lógica.
  - **Correção de acessibilidade encontrada na auditoria:** `static/portal/base.css` tinha
    `.site-nav { order: 3; }` no `@media (max-width: 480px)`, que reordenava visualmente a nav
    para depois da sessão/logout sem mover a ordem do DOM — o foco por teclado "pulava" fora da
    ordem visual em telas pequenas. Removido o `order`; a nav volta a acompanhar a ordem natural
    do DOM (brand → nav → sessão), validado por teclado no Chrome em 375px.
  - **Revisão de regressão cruzada:** login/logout, isolamento por empresa, adulteração de POST,
    CSRF, 403/404/405, formatter `brl`, faixa fiscal e badges revisados sem necessidade de
    correção adicional (188 testes preexistentes + os desta subetapa continuam verdes).
- **Testes:** 196 testes locais aprovados (188 preexistentes + 6 do Adendo 1 + 1 do Adendo 2 + 1
  E2E cruzado). `check`, `makemigrations --check` (sem mudanças), `migrate` e `pip check` ok.
- **Validação Chrome DevTools MCP concluída** (desktop e 375px), fluxo cruzado sequencial com
  dados fictícios (`example.invalid`, CNPJ zerado): CLIENT cria e envia (erro de valor zero
  exibido, sucesso confirmado, AGUARDANDO_REVISAO, faixa fiscal, evento SUBMITTED) → logout por
  POST → ACCOUNTANT localiza na fila, filtra por empresa, GET nos endpoints de ação confirmado
  como 405 sem alterar estado, devolve sem motivo (erro controlado) e com motivo (DEVOLVIDA,
  `review_note`, evento RETURNED com ator e motivo, saída da fila) → logout por POST → CLIENT vê
  o motivo, corrige o valor permitido pelo snapshot e reenvia (AGUARDANDO_REVISAO,
  `review_note` limpo, motivo preservado no histórico, terceiro evento SUBMITTED) → logout por
  POST → ACCOUNTANT aprova (APROVADA, quarto evento APPROVED, sem botões de ação, fora da fila;
  repetição da aprovação por requisição direta tratada sem 500 e sem quinto evento) → logout por
  POST → CLIENT confere o histórico final com os quatro eventos e a faixa fiscal. Em 375px:
  tabelas convertidas em cartões com `data-label`, sem rolagem horizontal; ordem de foco por
  teclado corrigida acompanha a ordem visual (brand → nav → sessão/Sair); foco branco no header e
  verde no conteúdo confirmados; botões "Aprovar"/"Devolver para correção" distinguíveis pelo
  texto; textarea do motivo sem overflow. Console e rede sem erros; estáticos 200/304; `runserver`
  encerrado e porta 8000 liberada ao final; nenhum artefato (`db.sqlite3`, screenshot, log)
  staged.
- **Nenhuma integração fiscal foi tocada.**
- **Próximo passo:** revisão final independente com Fable 5 (contexto fresco) sobre o commit
  desta entrega; correções pontuais pelo Sonnet se a revisão apontar algo; só depois PR e merge
  para `main`.

## Correções pós-revisão final

Branch: `feat/mvp-request-review-flow`.

- **LOW-1 corrigida:** a tela de escolha de preset
  (`templates/service_requests/client_preset_choice.html`) exibia o valor
  fixo com `R$ {{ preset.default_valor }}`, sem separador de milhar em
  pt-BR. Corrigido para `{{ preset.default_valor|brl }}`, reaproveitando o
  filtro compartilhado já usado nas demais telas. Teste de regressão em
  `apps/service_requests/tests_formatting.py`
  (`test_preset_choice_screen_shows_locked_value_formatted`), confirmando
  `R$ 1.234,56` e a ausência de `R$ 1234,56`.
- **LOW-2 corrigida:** os erros individuais de campo em
  `templates/includes/form_field.html` passaram a ficar num contêiner único
  com `role="alert"`, para serem anunciados por leitor de tela; label
  `for`/`id`, help text e múltiplos erros por campo preservados; nenhum
  JavaScript novo. `aria-describedby` não foi adicionado nesta correção —
  o requisito vinculante era `role="alert"`, e uma tag/abstração nova só
  para `aria-describedby` foi avaliada como fora do escopo mínimo desta
  correção. Teste de regressão em
  `apps/service_requests/tests_client_views.py`
  (`test_zero_valor_error_is_announced_as_accessible_alert`): POST de valor
  `"0"` retorna 200, mantém o erro em `form["valor"].errors`, o HTML contém
  `role="alert"` e nenhuma `EmissionRequest`/`ReviewEvent` é criada.
- **Testes:** 198 testes locais aprovados (196 preexistentes + 2 novos).
  Validação Chrome DevTools MCP focalizada nos dois cenários, em desktop e
  em emulação real de 375×720.
- **Nenhuma migração; nenhuma dependência nova; `models.py`, `domain.py` e
  `services.py` intocados.**
- **LOW-3 — risco técnico aceito (não implementado nesta branch):**
  `ReviewEvent.Meta.ordering` permanece `["created_at"]`. Um empate exato de
  `created_at` não tem desempate por `pk`. Nenhuma falha foi observada no
  fluxo atual, pois cada evento nasce numa requisição HTTP separada. A
  alteração foi adiada para evitar uma migração isolada de `Meta` no
  fechamento desta branch; deve ser reconsiderada junto de uma futura
  mudança de schema em `service_requests`.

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
