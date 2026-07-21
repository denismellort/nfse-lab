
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
