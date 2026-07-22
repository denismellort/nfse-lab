# Ambiente local de demonstração e teste manual

Este guia permite que **qualquer pessoa** suba o MVP no Windows, faça login como
cliente e como contador, e execute o fluxo completo — sem ajuda de um agente.

> **Aviso:** ambiente **local e fictício**, sem integração fiscal. Toda prévia é
> marcada **“DOCUMENTO SEM VALOR FISCAL”**. As senhas aqui são de demonstração;
> **nunca reutilize** essas credenciais.

---

## 1. Por que “nada abre” em `http://localhost:8000/`?

A aplicação roda no servidor de desenvolvimento do Django (`runserver`), um
processo em **primeiro plano**. Quando o terminal que o iniciou é fechado (ou o
agente que o iniciou termina), o processo morre e a porta 8000 deixa de
responder — o navegador mostra “conexão recusada”. **Não é defeito:** é preciso
manter o `runserver` em execução, num terminal aberto, enquanto você usa o site.

---

## 2. Pré-requisitos

- Windows com o repositório clonado.
- O ambiente virtual em `.venv` (as dependências já instaladas). Usando o
  executável completo `.venv\Scripts\python.exe`, **não é preciso “ativar” a
  venv**. Se o Django não estiver instalado, rode uma vez:
  `.venv\Scripts\python.exe -m pip install -r requirements.txt`.

---

## 3. Início rápido (a partir de um terminal novo)

```
# 1. abra o terminal na raiz do repositório (ajuste o caminho ao seu clone):
cd C:\caminho\para\nfse-lab

# 2. selecione a branch do MVP:
git switch feat/mvp-request-review-flow

# 3. aplique as migrações (cria as tabelas):
.venv\Scripts\python.exe manage.py migrate

# 4. limpe e recrie o ambiente de demonstração:
.venv\Scripts\python.exe manage.py setup_demo --reset --yes

# 5. inicie o servidor (DEIXE ESTE TERMINAL ABERTO):
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Quando o passo 5 imprimir algo como
`Starting development server at http://127.0.0.1:8000/` e ficar “parado”, o
servidor **está no ar**. Abra o navegador em **http://127.0.0.1:8000/**.

- `CTRL+C` no terminal **encerra** o servidor (o site para de responder).
- `localhost` e `127.0.0.1` são equivalentes aqui; use `127.0.0.1` para evitar
  ambiguidades de resolução de nome.
- O comando `setup_demo` imprime, ao final, as contas, a senha e as URLs úteis.

---

## 4. Contas de demonstração

Todas usam a **mesma senha**: `senha-demo-nfse` (default). Você pode trocá-la com
`--password <senha>` ou pela variável de ambiente `NFSE_DEMO_PASSWORD` (ver §9).

| Username | Papel | Acesso | Empresa |
|---|---|---|---|
| `contador.demo` | Contador (superusuário) | Admin + Fila de revisão | — |
| `assistente.demo` | Contador (sem backoffice) | **bloqueado (403)** — teste negativo | — |
| `cliente.aurora` | Cliente | Portal do cliente | Aurora Tecnologia Ltda. — Demo |
| `cliente.horizonte` | Cliente | Portal do cliente | Horizonte Clínica Integrada Ltda. — Demo |
| `cliente.estacao` | Cliente | Portal do cliente | Estação Criativa Comércio Ltda. — Demo (inativa) |
| `cliente.semempresa` | Cliente | Página “sem empresa” | — (sem vínculo) |

> `assistente.demo` autentica, mas por ser **contador sem acesso ao backoffice**
> o redirecionamento pós-login termina numa página **403**, e `/revisao/`
> também retorna 403. Isso é o comportamento esperado do MVP (autorização
> superusuário-only), **não** uma credencial inválida.

### URLs úteis
- Login: `http://127.0.0.1:8000/login/`
- Portal do cliente: `http://127.0.0.1:8000/cliente/`
- Fila do contador: `http://127.0.0.1:8000/revisao/`
- Admin: `http://127.0.0.1:8000/admin/`

---

## 5. O que o ambiente contém

- **3 empresas:** Aurora e Horizonte (ativas), Estação (inativa).
- **6 presets:** com valor fixo ou editável, complemento editável ou bloqueado,
  incluindo um preset inativo (Aurora “Serviço antigo”).
- **18 solicitações** em vários estados: **3 aguardando revisão**, **5
  devolvidas**, **10 aprovadas**. A empresa **Aurora tem 12** (a lista do cliente
  pagina em 2 páginas). A empresa inativa tem 2 solicitações **históricas**.

---

## 6. Roteiro manual de teste

Para cada cenário: **usuário → URL → ação → resultado esperado**. Para voltar ao
estado inicial a qualquer momento, rode `setup_demo --reset --yes` (§10).

### Cenário 1 — abrir o sistema
`migrate` → `setup_demo --reset --yes` → `runserver` (terminal aberto) → abrir
`http://127.0.0.1:8000/` → cai na página de login.

### Cenário 2 — cliente Aurora
1. Login `cliente.aurora`.
2. Confira o nome da empresa na home.
3. “Minhas solicitações” → **12 itens, 2 páginas** (confira a paginação).
4. Abra uma **APROVADA** → veja o histórico.
5. Abra uma **DEVOLVIDA** → veja o motivo.
6. Corrija o campo permitido e reenvie → status vira **AGUARDANDO_REVISAO**.
7. Logout.

### Cenário 3 — contador
1. Login `contador.demo`.
2. Abra a **Fila de revisão** (`/revisao/`).
3. Filtre por empresa.
4. Localize a solicitação reenviada no cenário 2.
5. Abra o detalhe → **Aprovar**.
6. Veja o evento **APPROVED**; confirme que saiu da fila.
7. Abra o **Admin** → `EmissionRequest` é **somente leitura**.
8. Logout.

### Cenário 4 — fluxo de devolução
1. Como `contador.demo`, escolha uma **AGUARDANDO_REVISAO**.
2. Tente **devolver sem motivo** → erro controlado, sem mudança de estado.
3. Devolva **com motivo**.
4. Entre como o cliente correspondente → veja o motivo → corrija e reenvie.

### Cenário 5 — isolamento por empresa
1. Como `cliente.aurora`, tente abrir uma solicitação da Horizonte pela URL
   (`/cliente/solicitacoes/<pk-da-horizonte>/`).
2. Resultado: **404**; nenhum dado da outra empresa aparece.

### Cenário 6 — autorização
1. Login `assistente.demo` → o pós-login retorna **403**; `/revisao/` → **403**.
2. Login `cliente.semempresa` → página controlada “sem empresa” (HTTP 200), sem
   erro 500.

### Cenário 7 — empresa/preset inativo
1. Login `cliente.estacao` → o histórico da empresa inativa é **visível**.
2. “Nova solicitação” **não oferece presets** (criação indisponível).
3. Como `cliente.aurora`, o preset inativo (“Serviço antigo”) **não aparece**
   para nova solicitação.

### Cenário 8 — mobile
1. Abra o DevTools → emule **375 × 720**.
2. Confira navegação, listas em **cartões** (sem scroll horizontal), foco de
   teclado visível e mensagens legíveis.

---

## 7. Como parar o servidor
No terminal do `runserver`, pressione **`CTRL+C`**. O site para de responder
imediatamente (é o comportamento esperado).

## 8. Como resetar o ambiente
- **Limpeza seletiva (recomendada)** — remove os dados de demonstração e os
  resíduos legados conhecidos, e recria tudo:
  ```
  .venv\Scripts\python.exe manage.py setup_demo --reset --yes
  ```
- **Limpeza total local (banco muito bagunçado)** — cria um **backup**
  (`db.sqlite3.bak-<n>`, ignorado pelo Git), apaga **todos** os dados locais e
  recria o catálogo:
  ```
  .venv\Scripts\python.exe manage.py setup_demo --reset-all --yes
  ```
  Só funciona com `DEBUG=True`, banco **SQLite** e caminho exatamente
  `db.sqlite3` na raiz do projeto.
- **Execução idempotente (sem apagar)** — garante o catálogo sem duplicar:
  ```
  .venv\Scripts\python.exe manage.py setup_demo
  ```
  Uma solicitação demo alterada por você durante o teste é reportada como
  “modificada pelo uso manual” e **não é revertida**; use `--reset --yes` para
  restaurar.

## 9. Senha das contas
Prioridade: `--password <senha>` **>** variável `NFSE_DEMO_PASSWORD` **>**
default `senha-demo-nfse`. Exemplos:
```
.venv\Scripts\python.exe manage.py setup_demo --reset --yes --password "minha-senha-demo"
$env:NFSE_DEMO_PASSWORD = "outra-senha"; .venv\Scripts\python.exe manage.py setup_demo --reset --yes
```
A senha efetivamente usada é sempre impressa ao final do comando.

## 10. Script de conveniência (opcional)
`scripts\start_demo.ps1` apenas orquestra `migrate` → `setup_demo` →
`runserver` (nenhuma lógica de dados vive no script):
```
powershell -ExecutionPolicy Bypass -File scripts\start_demo.ps1
powershell -ExecutionPolicy Bypass -File scripts\start_demo.ps1 -Reset -Port 8001 -Password "minha-senha"
powershell -ExecutionPolicy Bypass -File scripts\start_demo.ps1 -ResetAll
```
`-Reset` e `-ResetAll` são mutuamente exclusivos.

---

## 11. Solução de problemas

| Sintoma | Causa provável / solução |
|---|---|
| “localhost recusou a conexão” | O `runserver` não está rodando. Volte ao passo 5 e deixe o terminal aberto. |
| “porta 8000 já está em uso” | Veja quem usa: `netstat -ano \| findstr :8000`. Use outra porta: `runserver 127.0.0.1:8001`. |
| `No module named django` | A venv não tem as dependências: `.venv\Scripts\python.exe -m pip install -r requirements.txt`. |
| “no such table” / nenhuma tabela | Faltou `migrate`. Rode o passo 3. |
| “usuário ou senha inválidos” | Confira a senha (§9). Recrie com `setup_demo --reset --yes`. |
| Não aparecem presets | Empresa/preset inativo, ou faltou `setup_demo`. Rode o passo 4. |
| Não aparecem solicitações | Faltou `setup_demo`, ou você está logado com o cliente errado. |
| ACCOUNTANT recebe 403 | Esperado para `assistente.demo` (sem backoffice). Use `contador.demo`. |
| CLIENT “não possui empresa” | Esperado para `cliente.semempresa`. Use `cliente.aurora`/`cliente.horizonte`. |
| “quero apagar tudo e começar de novo” | `setup_demo --reset --yes` (seletivo) ou `--reset-all --yes` (total, com backup). |
| “o agente terminou e a página parou” | O `runserver` do agente foi encerrado. Suba o seu (passo 5). |
| `db.sqlite3` aparece modificado | Normal: é o banco local (ignorado pelo Git). Nunca é versionado. |
| “o servidor ainda está rodando?” | Se o terminal do `runserver` está aberto e “parado” após a mensagem de start, sim. `CTRL+C` encerra. |

Não desative firewall, CSRF ou proteções de segurança para “resolver” um
problema de conexão — diagnostique pela tabela acima.
