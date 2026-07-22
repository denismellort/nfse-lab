# Contrato visual do portal — "Guichê fiscal sóbrio"

Fundação de UI compartilhada pelos fluxos do cliente e do contador. Portal
contábil operacional: alta legibilidade, baixa carga cognitiva, sem estética
promocional. Server-rendered, sem framework frontend, sem fonte remota, sem
JavaScript novo, sem animações ou gradientes.

## Tokens (`static/portal/base.css`)

| Token | Valor | Uso |
|---|---|---|
| `--bg` | `#f6f7f4` | fundo da página |
| `--card` | `#ffffff` | cartões e superfícies |
| `--border` | `#cfd4cc` | bordas padrão |
| `--fg` | `#1a1c1a` | texto principal |
| `--action` | `#14532d` | header, links, botão primário |
| `--alert` | `#9a3412` | devolução, erro, faixa fiscal |

Cartões: raio de 4px.

## Tipografia

- Texto e labels: `system-ui`/"Segoe UI" (`--font-sans`).
- Dados variáveis (valores, datas, CNPJ, número de solicitação): classe
  `.data`, fonte monoespaçada `Consolas`/"Cascadia Mono" (`--font-data`).
  Nunca usar monospace em parágrafos ou labels.
- Dinheiro é sempre `Decimal` formatado em pt-BR na camada de apresentação;
  nenhum arredondamento de exibição decide regra de negócio. O formatter
  compartilhado é o filtro de template `brl`
  (`apps.service_requests.templatetags.service_request_extras`): recebe um
  `Decimal` (nunca converte para `float`), sempre exibe duas casas decimais,
  ponto de milhar, vírgula de centavos e prefixo `R$` (ex.: `Decimal("1234.56")`
  → `R$ 1.234,56`); valor ausente ou não numérico retorna `—`. Usado em todas
  as telas do cliente e do contador que exibem valor.

## Componentes

- **Navegação** (`.site-header`, `.site-nav`): definida por papel via
  `apps.accounts.context_processors.portal_navigation`, que reexpõe
  `apps.accounts.access.can_access_backoffice` sem duplicar a regra. Estado
  atual: cliente → "Início" (`client_home`) e "Minhas solicitações"
  (`client_request_list`); backoffice autorizado → "Fila de revisão"
  (`review_queue`) e "Admin" (`admin:index`); anônimo → sem navegação
  interna. Novos itens só entram quando a rota correspondente existir.
- **Badge de status** (`templates/includes/status_badge.html`): recebe
  `status` (código) e `label` (texto). Borda simples de 1px, alto contraste,
  **sempre com rótulo textual** — nunca só cor. Estados: `RASCUNHO` (cinza),
  `AGUARDANDO_REVISAO` (âmbar escuro), `APROVADA` (verde), `DEVOLVIDA`
  (`--alert`).
- **Faixa fiscal** (`templates/includes/fiscal_disclaimer.html`): "DOCUMENTO
  SEM VALOR FISCAL" como faixa horizontal de largura total. Proibido:
  diagonal, rotação, textura, efeito de carimbo.
- **Histórico** (`templates/includes/history.html`): recebe `events`, um
  iterável de itens com `actor`, `action`, `timestamp` e `note` opcional.
- **Campo de formulário** (`templates/includes/form_field.html`): recebe
  `field` (BoundField do Django); renderiza label, widget, help text e erros.
  Os erros individuais do campo ficam num contêiner único com
  `role="alert"`, para serem anunciados por leitor de tela sem duplicar a
  mensagem. Valor bloqueado por preset é exibido como texto estático
  (`.field-static`), nunca como input, mesmo que reaproveite o mesmo
  espaçamento visual.
- **Paginação** (`templates/includes/pagination.html`): recebe `page_obj`.
- **Tabelas e listas responsivas** (`table.data-table`, `.item-list`): abaixo
  de ~480px a tabela vira lista empilhada (`data-label` por célula).
- **Estado vazio** (`.empty-state`).
- **Botões**: `.btn-primary` (ação principal), `.btn-secondary` (ação
  secundária), `.btn-danger` (ação destrutiva/devolução).

## Acessibilidade

- Foco de teclado sempre visível (`:focus-visible`, contorno de 3px na cor de
  ação).
- Contraste AA nos badges e na faixa fiscal.
- Mensagens de sistema mantêm `role="status"`; alertas de formulário mantêm
  `role="alert"` — tanto os erros de campo individuais quanto os
  `non_field_errors`.
- Nenhuma regra de negócio depende de JavaScript — a interface é
  server-rendered e funciona sem JS novo.

## Responsividade

Layout único para desktop; abaixo de ~480px a navegação e as tabelas mudam
para empilhamento vertical (ver `@media (max-width: 480px)` em
`base.css`).
