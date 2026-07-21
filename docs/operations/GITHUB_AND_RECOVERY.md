# GitHub, sincronização e recuperação

## Estado registrado

- Data da configuração: 2026-07-21 10:28:51 -03:00
- Conta GitHub: denismellort
- Repositório: denismellort/nfse-lab
- Visibilidade: privada
- Remote: origin
- URL remota: https://github.com/denismellort/nfse-lab.git
- Branch principal: main
- Commit existente no momento da configuração: 9603cd7
- Autenticação: GitHub CLI usando HTTPS e credencial do Windows
- E-mail dos commits: 212795554+denismellort@users.noreply.github.com
- Ambiente Python registrado: Python 3.14.5

## Motivo da configuração

O projeto já possuía um repositório Git local, mas seu histórico existia somente no disco deste computador.

O GitHub privado foi adicionado para:

- manter uma cópia remota do código e da documentação;
- permitir recuperação em caso de falha ou perda do computador;
- permitir trabalho em outra máquina;
- compartilhar o projeto com colaboradores e agentes autorizados;
- permitir futuras revisões, pull requests e testes automáticos.

## Relação entre Git local e GitHub

O trabalho continua sendo realizado localmente.

- git commit registra uma versão no computador;
- git push envia os commits locais ao GitHub;
- git pull traz commits remotos para o computador.

Arquivos alterados, mas ainda não commitados e enviados, não aparecem no GitHub.

## Correção da identidade dos commits

Antes do primeiro push, os commits locais foram reescritos para usar o endereço noreply da conta GitHub.

Isso foi feito porque os commits anteriores utilizavam um endereço de exemplo. Como o histórico ainda não havia sido publicado, a correção foi realizada antes da criação do remoto.

Uma branch local temporária chamada backup/pre-github-email-rewrite foi criada antes da reescrita.

## Arquivos sensíveis

O repositório remoto não deve conter:

- certificados ou chaves;
- arquivos .env;
- HARs com cookies ou sessões;
- XMLs e PDFs com dados pessoais;
- ambiente virtual Python;
- documentos brutos classificados como sensíveis.

Esses arquivos são excluídos pelo .gitignore.

O GitHub não é backup de arquivos ignorados. Eles precisam de armazenamento separado e protegido.

## Rotina normal

No início de uma sessão:

    git pull --ff-only
    git status

Antes de criar um commit:

    git diff
    git status
    git add <arquivos>
    git diff --cached

Depois da revisão:

    git commit -m "tipo: descrição objetiva"
    git push

Push e operações destrutivas devem continuar dependendo de revisão humana.

## Recuperação em outro computador

Instalar Git, Python, VS Code e GitHub CLI.

Autenticar:

    gh auth login --hostname github.com --git-protocol https --web

Clonar:

    gh repo clone denismellort/nfse-lab
    Set-Location nfse-lab

Recriar o ambiente Python:

    py -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements-dev.txt

Abrir o projeto:

    code .

## Agentes

Claude Code e Codex no VS Code trabalham diretamente nos arquivos locais.

CLAUDE.md e AGENTS.md fornecem as diretrizes do projeto, mas não substituem revisão humana.

Agentes conectados somente ao GitHub enxergam o conteúdo do último push, não alterações locais ainda não sincronizadas.
