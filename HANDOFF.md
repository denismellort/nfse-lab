
## Etapa 2.1 — correções pós-revisão (backoffice restrito a superusuários)

Mesma branch `feat/mvp-auth-admin`, segundo commit. Uma revisão externa da Etapa 2 apontou 5
problemas; todos foram verificados contra o código e a documentação oficial (Context7/Django 5.2 e
a fonte de `AutocompleteJsonView`) e confirmados. Sem alteração de schema — nenhuma migração nova.

### Reporte honesto sobre a validação anterior

A validação em navegador da Etapa 2 usou `contador.demo` como **superusuário**, o que mascarou uma
falha real: um ACCOUNTANT `is_staff` **não superusuário** entrava no índice do Admin (HTTP 200) mas
não conseguia administrar nada, pois `AdminSite.has_permission` só libera a entrada no site — cada
modelo continua dependendo de `has_view/add/change/delete_permission`, que só o superusuário tem
automaticamente. **A pendência "nenhuma bloqueante" reportada ao final da Etapa 2 estava incorreta**
neste ponto.

### Problemas corrigidos

1. **Backoffice sem permissões reais.** Política adotada: **backoffice restrito a superusuários
   ACCOUNTANT** (opção simples do MVP; permissões granulares para funcionários não superusuários
   ficam para uma etapa posterior). Fonte única de verdade:
   `can_access_backoffice(user) = is_active and is_staff and is_superuser and is_accountant`
   em `apps/accounts/access.py`, usada pelo `AccountantAdminSite.has_permission` **e** pelo
   roteamento de login/raiz (não há mais duas regras divergentes).
2. **Autocomplete de `ClientProfile.user` podia sugerir ACCOUNTANT.** Confirmado na fonte do Django:
   `AutocompleteJsonView` usa o queryset do ModelAdmin remoto + `limit_choices_to` do campo — ignora
   o queryset do ModelForm. Corrigido para `autocomplete_fields = ("company",)`; `user` volta a ser
   um `<select>` normal, filtrado pelo `ClientProfileAdminForm` (só CLIENT).
3. **ACCOUNTANT sem backoffice caía no login do Admin.** Login e raiz agora usam o mesmo
   `can_access_backoffice`; ACCOUNTANT sem esse predicado recebe 403 controlado, sem loop.
4. **Promoção de CLIENT vinculado a ACCOUNTANT deixava `ClientProfile` órfão.**
   `PortalUserChangeForm.clean()` agora rejeita mudar `role` para ACCOUNTANT quando o usuário já
   possui `client_profile`.
5. **Testes de CSRF não exerciam a proteção real.** Adicionado `CsrfProtectionTests` com
   `Client(enforce_csrf_checks=True)`: login/logout sem token → 403 (sessão permanece intacta no
   logout); com token válido → funcionam normalmente.

### Estados de usuário válidos (política definitiva)

- **CLIENT**: `is_staff=False` e `is_superuser=False`.
- **ACCOUNTANT de backoffice**: `is_staff=True` e `is_superuser=True` (superusuário).
- Criação de usuário pelo Admin (`PortalUserCreationForm`) gera **somente CLIENT comum** — o
  `save()` força `role/is_staff/is_superuser` para os valores seguros, **inclusive se o POST vier
  adulterado** com esses campos (testado). Contadores continuam sendo criados por
  `createsuperuser`. `PortalUserChangeForm` impõe as 4 combinações válidas/invalidas na alteração.

### Arquivos alterados

`apps/accounts/access.py` (`can_access_backoffice`), `portal/admin.py` (gate usa o predicado),
`apps/accounts/views.py` (login/raiz usam o predicado), `apps/accounts/forms.py`
(`PortalUserCreationForm` reescrito sobre `AdminUserCreationForm` com `save()` seguro;
`PortalUserChangeForm` com coerência completa), `apps/accounts/admin.py` (`add_fieldsets` padrão —
sem papel/permissão na criação), `apps/companies/admin.py` (autocomplete só em `company`),
`apps/accounts/tests_auth.py` e `tests_admin.py` (testes novos).

### Testes

72 testes no total (60 da Etapa 2 preservados + 12 novos/reescritos), todos aprovados. Novidades:
ACCOUNTANT não superusuário negado no login e na raiz (sem loop); superusuário ACCOUNTANT
administra de fato (changelists de `company`/`clientprofile`/`preset`/`user` retornam 200 **e**
mostram dados reais, não apenas o índice); criação via `admin:accounts_user_add` — normal e com POST
adulterado — sempre gera CLIENT seguro; as 4 combinações de coerência no `PortalUserChangeForm` +
bloqueio de promoção com `client_profile`; CSRF real (4 testes). `check` ok; `makemigrations --check`
sem mudanças; `pip check` ok; `git diff --check` limpo.

### Validação no navegador (revalidação)

Login como ACCOUNTANT não superusuário → página "Acesso negado" (403 controlado, sem 500, sem loop).
Login como superusuário ACCOUNTANT → changelist de Empresas mostra "Empresa Demonstracao" (dado
real, prova de administração de fato). Formulário de `ClientProfile`: campo `user` é um `<select>`
normal listando apenas `cliente.demo`/`cliente.sem.vinculo` (nenhum ACCOUNTANT); campo `company`
mantém o widget de autocomplete (select2). Console e rede sem erros 500. Servidor encerrado e
sessão do Chrome devolvida a `about:blank` ao final; nenhum artefato entrou no Git.

### Pendências / próxima etapa

Permissões granulares para ACCOUNTANT não superusuário ficam deliberadamente fora desta etapa
(risco de elevação de privilégio ao editar permissões de outros usuários; requer desenho
específico). Próxima etapa recomendada: Etapa 3 — fluxo de solicitação de emissão.

## Etapa 2 do MVP concluída — autenticação, controle de acesso e backoffice

Branch: `feat/mvp-auth-admin` (a partir de `main` em `6167825`). Sem alteração de
schema — nenhuma migração nova.

### Decisões adotadas

- Login por sessão nativo: `RoleBasedLoginView(LoginView)` sobrescreve apenas
  `get_default_redirect_url()` (destino por papel: ACCOUNTANT → Admin, CLIENT →
  página do cliente, papel desconhecido → 403). O tratamento seguro de `next`
  (anti open redirect) permanece o nativo do `RedirectURLMixin`.
  `redirect_authenticated_user` deixado desabilitado de propósito.
- Logout por POST (nativo `LogoutView`, GET retorna 405). `LOGIN_REDIRECT_URL =
  "root"` e `LOGOUT_REDIRECT_URL = "login"` (neutros).
- Admin restrito por `AccountantAdminSite.has_permission`
  (`is_active AND is_staff AND is_accountant`), ativado via
  `PortalAdminConfig.default_site` — os `@admin.register` existentes seguem
  registrados no site custom sem alteração. CLIENT nunca entra no Admin, mesmo
  com `is_staff=True` acidental.
- Coerência role↔is_staff imposta no form do Admin (`apps/accounts/forms.py`):
  CLIENT exige `is_staff=False`; ACCOUNTANT exige `is_staff=True`. `role` e
  `is_staff` visíveis já na criação de usuário.
- `ClientProfileAdminForm`: campo `user` lista apenas CLIENT e rejeita ACCOUNTANT.
- Controle de acesso reutilizável: `RoleRequiredMixin` (baseado em `AccessMixin`),
  decisão central em `dispatch()` — anônimo → login com `next`; papel errado →
  `PermissionDenied` (403). Reutilizável na Etapa 3.
- Cliente sem `ClientProfile`: página controlada 200 (`accounts/no_company.html`),
  sem traceback e sem dados de outra empresa.

### Arquivos principais

- Criados: `portal/admin.py`, `portal/apps.py`, `apps/accounts/access.py`,
  `apps/accounts/views.py`, `apps/accounts/forms.py`, `apps/companies/forms.py`,
  `templates/` (base, registration/login, accounts/client_home,
  accounts/no_company, 403) e `static/portal/base.css`.
- Modificados: `portal/settings.py` (INSTALLED_APPS → PortalAdminConfig,
  redirects neutros, STATICFILES_DIRS), `portal/urls.py` (root/login/logout/
  cliente), `apps/accounts/admin.py`, `apps/companies/admin.py`,
  `apps/presets/admin.py`.

### Rotas

`""` (root, roteia por papel), `login/`, `logout/` (POST), `cliente/`, `admin/`.

### Testes

60 testes no total (20 da Etapa 1 preservados + 40 novos), todos aprovados.
Cobrem: login/erros/inativo/`next` seguro e inseguro, redirecionamento por papel,
logout POST/GET, página do cliente (com e sem vínculo), acesso ao Admin por papel,
integração do `AdminSite` (site é `AccountantAdminSite` e registros carregados),
coerência role↔is_staff (dois estados inválidos), `ClientProfileAdminForm` e a
preservação das proteções da Etapa 1. `check` ok; `makemigrations --check` sem
mudanças; `pip check` ok; `git diff --check` limpo.

### Validação no navegador (Chrome DevTools MCP)

Ferramentas: `list_pages`, `new_page`, `navigate_page`, `take_snapshot`,
`fill_form`, `click`, `list_console_messages`, `list_network_requests`,
`resize_page`, `take_screenshot`, `close_page`. Cenários confirmados: raiz anônima
→ login; erro genérico em credencial inválida; CLIENT → página + empresa; `/admin/`
como CLIENT → bloqueado (redirect ao login do Admin, sem 500); logout POST encerra
sessão; ACCOUNTANT → Admin com empresas/usuários/perfis/presets administráveis e
"Eventos de revisão" apenas em leitura; cliente sem perfil → página controlada;
console e rede sem erros/500; layout legível em viewport 375px. Correção feita após
a inspeção: `STATICFILES_DIRS` faltava (CSS 404) → adicionado; revalidado.
Dados fictícios locais em `db.sqlite3` (ignorado); nenhum segredo versionado.

### Pendências / próxima etapa

Nada bloqueante. Próxima etapa recomendada: Etapa 3 — fluxo de solicitação de
emissão pelo cliente (seleção de preset, campos editáveis controlados, envio) e
telas de revisão/aprovação/devolução do contador, reutilizando `RoleRequiredMixin`.

## Etapa 1 do MVP concluída — fundação Django

- Etapa 1 (esqueleto + modelos + migrações + testes de domínio) concluída.
- Stack: Django 5.2.16 e SQLite (dev local no Windows), monólito modular.
- Modelos criados:
  - `accounts.User` (customizado desde a primeira migração, com papel
    ACCOUNTANT/CLIENT);
  - `companies.Company` (CNPJ como texto livre, sem validação fiscal) e
    `companies.ClientProfile` (vínculo usuário-empresa);
  - `presets.Preset` (valores padrão + flags de campos editáveis pelo cliente);
  - `service_requests.EmissionRequest` e `service_requests.ReviewEvent`.
- Máquina de estados da solicitação criada em `apps/service_requests/domain.py`
  (RASCUNHO → AGUARDANDO_REVISAO → APROVADA/DEVOLVIDA) e orquestrada em
  `services.py`, fora das views.
- Migrações iniciais criadas e versionadas (uma por app); `migrate` aplicado.
- 9 testes de domínio aprovados (`python manage.py test`).
- Ainda não há telas: apenas o Django Admin básico está registrado.
- Próxima etapa recomendada: autenticação (login por papel) e refinamento do
  Admin do contador.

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

- Repositório privado criado: denismellort/nfse-lab.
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
