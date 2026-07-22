"""Catálogo declarativo dos dados de demonstração local (sem lógica de banco).

Consumido por ``setup_demo``. Todos os dados são **fictícios e exclusivos do
ambiente local**: e-mails em ``example.invalid``, CNPJs claramente falsos,
nenhuma PII, nenhuma marca real, nenhuma credencial de produção.

Este módulo é só dados: não importa modelos nem toca o banco. A montagem, a
idempotência e as guardas de segurança ficam no comando.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

# --- Senha de demonstração -------------------------------------------------
# Fictícia, pública e exclusiva do ambiente local. Substituível por
# ``--password`` ou pela variável de ambiente abaixo. Nunca reutilizar.
DEFAULT_DEMO_PASSWORD = "senha-demo-nfse"
DEMO_PASSWORD_ENV = "NFSE_DEMO_PASSWORD"

# --- Empresas --------------------------------------------------------------
COMPANY_AURORA = "Aurora Tecnologia Ltda. — Demo"
COMPANY_HORIZONTE = "Horizonte Clínica Integrada Ltda. — Demo"
COMPANY_ESTACAO = "Estação Criativa Comércio Ltda. — Demo"

# ``active`` é o estado FINAL desejado. A empresa inativa (Estação) é criada
# ativa, recebe presets e solicitações históricas e só então é desativada.
COMPANIES = [
    {"name": COMPANY_AURORA, "cnpj": "11.111.111/0001-11", "active": True},
    {"name": COMPANY_HORIZONTE, "cnpj": "22.222.222/0001-22", "active": True},
    {"name": COMPANY_ESTACAO, "cnpj": "33.333.333/0001-33", "active": False},
]

# Cliente responsável por cada empresa (cria e corrige as solicitações).
CLIENT_BY_COMPANY = {
    COMPANY_AURORA: "cliente.aurora",
    COMPANY_HORIZONTE: "cliente.horizonte",
    COMPANY_ESTACAO: "cliente.estacao",
}

# --- Usuários --------------------------------------------------------------
# kind: "superuser" (ACCOUNTANT + staff + superuser), "accountant_plain"
# (ACCOUNTANT + staff, sem superuser → sem backoffice, 403 controlado),
# "client" (CLIENT; ``company`` define o ClientProfile, ou None = sem vínculo).
USERS = [
    {"username": "contador.demo", "kind": "superuser", "company": None},
    {"username": "assistente.demo", "kind": "accountant_plain", "company": None},
    {"username": "cliente.aurora", "kind": "client", "company": COMPANY_AURORA},
    {"username": "cliente.horizonte", "kind": "client", "company": COMPANY_HORIZONTE},
    {"username": "cliente.estacao", "kind": "client", "company": COMPANY_ESTACAO},
    {"username": "cliente.semempresa", "kind": "client", "company": None},
]

ACCOUNTANT_USERNAME = "contador.demo"

# --- Presets ---------------------------------------------------------------
PRESET_AURORA_CONSULTORIA = "Consultoria mensal"
PRESET_AURORA_DEV = "Desenvolvimento sob demanda"
PRESET_AURORA_ANTIGO = "Serviço antigo"
PRESET_HORIZONTE_CLINICO = "Atendimento clínico administrativo"
PRESET_HORIZONTE_SUPORTE = "Suporte operacional"
PRESET_ESTACAO_ENCERRADO = "Serviço encerrado"

PRESETS = [
    {
        "company": COMPANY_AURORA,
        "name": PRESET_AURORA_CONSULTORIA,
        "service_description": "Consultoria mensal de tecnologia (pacote fixo).",
        "default_valor": Decimal("2500.00"),
        "allow_edit_valor": False,
        "allow_edit_complemento": True,
        "active": True,
    },
    {
        "company": COMPANY_AURORA,
        "name": PRESET_AURORA_DEV,
        "service_description": "Desenvolvimento de software sob demanda.",
        "default_valor": None,
        "allow_edit_valor": True,
        "allow_edit_complemento": True,
        "active": True,
    },
    {
        "company": COMPANY_AURORA,
        "name": PRESET_AURORA_ANTIGO,
        "service_description": "Serviço descontinuado (preset inativo).",
        "default_valor": Decimal("1200.00"),
        "allow_edit_valor": False,
        "allow_edit_complemento": False,
        "active": False,
    },
    {
        "company": COMPANY_HORIZONTE,
        "name": PRESET_HORIZONTE_CLINICO,
        "service_description": "Serviço administrativo de atendimento clínico.",
        "default_valor": Decimal("480.00"),
        "allow_edit_valor": False,
        "allow_edit_complemento": False,
        "active": True,
    },
    {
        "company": COMPANY_HORIZONTE,
        "name": PRESET_HORIZONTE_SUPORTE,
        "service_description": "Suporte operacional recorrente.",
        "default_valor": None,
        "allow_edit_valor": True,
        "allow_edit_complemento": False,
        "active": True,
    },
    {
        "company": COMPANY_ESTACAO,
        "name": PRESET_ESTACAO_ENCERRADO,
        "service_description": "Serviço histórico de empresa encerrada.",
        "default_valor": Decimal("990.00"),
        "allow_edit_valor": False,
        "allow_edit_complemento": False,
        "active": True,
    },
]

# --- Solicitações ----------------------------------------------------------
# Estados finais possíveis (dirigidos pelos serviços de domínio):
FINAL_WAITING = "AGUARDANDO_REVISAO"
FINAL_RETURNED = "DEVOLVIDA"
FINAL_APPROVED = "APROVADA"
FINAL_APPROVED_AFTER_FIX = "APROVADA_APOS_CORRECAO"

# Motivos de devolução legíveis (reutilizados).
MOTIVO_PERIODO = "Informe o período exato da prestação do serviço."
MOTIVO_VALOR = "Confirme o valor antes do reenvio."
MOTIVO_DETALHE = "Detalhe melhor o serviço executado."
MOTIVO_REVEJA = "Reveja os dados e reenvie."

# Cada solicitação tem um ``tomador`` reservado e único: junto de
# (company, preset, competencia) forma a CHAVE NATURAL determinística usada
# para idempotência. O ``tomador`` não muda durante a correção.
#
# Campos por cenário:
#   tomador, company, preset, competencia, final
#   valor            -> valor enviado na criação (só para preset de valor editável)
#   valor_corrigido  -> valor após a correção (só em APROVADA_APOS_CORRECAO)
#   complemento      -> complemento (só para preset de complemento editável)
#   motivo           -> motivo da devolução (cenários RETURNED / APPROVED_AFTER_FIX)
REQUESTS = [
    # --- Aurora (12) — cobre a paginação da lista do cliente (2 páginas) ---
    {"tomador": "Comércio Modelo Ltda. — Demo #01", "company": COMPANY_AURORA,
     "preset": PRESET_AURORA_CONSULTORIA, "competencia": date(2026, 1, 1),
     "complemento": "Referente a janeiro.", "final": FINAL_WAITING},
    {"tomador": "Associação Exemplo — Demo #02", "company": COMPANY_AURORA,
     "preset": PRESET_AURORA_DEV, "competencia": date(2026, 2, 1),
     "valor": Decimal("3200.00"), "complemento": "Sprint de fevereiro.",
     "final": FINAL_WAITING},
    {"tomador": "Escritório Referência — Demo #03", "company": COMPANY_AURORA,
     "preset": PRESET_AURORA_CONSULTORIA, "competencia": date(2026, 1, 1),
     "final": FINAL_RETURNED, "motivo": MOTIVO_PERIODO},
    {"tomador": "Cooperativa Simulada — Demo #04", "company": COMPANY_AURORA,
     "preset": PRESET_AURORA_DEV, "competencia": date(2026, 3, 1),
     "valor": Decimal("1800.00"), "final": FINAL_RETURNED, "motivo": MOTIVO_PERIODO},
    {"tomador": "Comércio Modelo Ltda. — Demo #05", "company": COMPANY_AURORA,
     "preset": PRESET_AURORA_CONSULTORIA, "competencia": date(2025, 12, 1),
     "final": FINAL_RETURNED, "motivo": MOTIVO_PERIODO},
    {"tomador": "Associação Exemplo — Demo #06", "company": COMPANY_AURORA,
     "preset": PRESET_AURORA_CONSULTORIA, "competencia": date(2025, 11, 1),
     "final": FINAL_APPROVED},
    {"tomador": "Escritório Referência — Demo #07", "company": COMPANY_AURORA,
     "preset": PRESET_AURORA_DEV, "competencia": date(2025, 10, 1),
     "valor": Decimal("5400.00"), "final": FINAL_APPROVED},
    {"tomador": "Cooperativa Simulada — Demo #08", "company": COMPANY_AURORA,
     "preset": PRESET_AURORA_CONSULTORIA, "competencia": date(2025, 9, 1),
     "final": FINAL_APPROVED},
    {"tomador": "Comércio Modelo Ltda. — Demo #09", "company": COMPANY_AURORA,
     "preset": PRESET_AURORA_DEV, "competencia": date(2025, 8, 1),
     "valor": Decimal("2750.00"), "final": FINAL_APPROVED},
    {"tomador": "Associação Exemplo — Demo #10", "company": COMPANY_AURORA,
     "preset": PRESET_AURORA_CONSULTORIA, "competencia": date(2025, 7, 1),
     "final": FINAL_APPROVED},
    {"tomador": "Escritório Referência — Demo #11", "company": COMPANY_AURORA,
     "preset": PRESET_AURORA_DEV, "competencia": date(2026, 4, 1),
     "valor": Decimal("1000.00"), "valor_corrigido": Decimal("4200.00"),
     "final": FINAL_APPROVED_AFTER_FIX, "motivo": MOTIVO_VALOR},
    {"tomador": "Cooperativa Simulada — Demo #12", "company": COMPANY_AURORA,
     "preset": PRESET_AURORA_DEV, "competencia": date(2026, 5, 1),
     "valor": Decimal("900.00"), "valor_corrigido": Decimal("3600.00"),
     "final": FINAL_APPROVED_AFTER_FIX, "motivo": MOTIVO_VALOR},

    # --- Horizonte (4) — fila enxuta ---
    {"tomador": "Comércio Modelo Ltda. — Demo #13", "company": COMPANY_HORIZONTE,
     "preset": PRESET_HORIZONTE_CLINICO, "competencia": date(2026, 6, 1),
     "final": FINAL_WAITING},
    {"tomador": "Associação Exemplo — Demo #14", "company": COMPANY_HORIZONTE,
     "preset": PRESET_HORIZONTE_SUPORTE, "competencia": date(2026, 5, 1),
     "valor": Decimal("1500.00"), "final": FINAL_RETURNED, "motivo": MOTIVO_DETALHE},
    {"tomador": "Escritório Referência — Demo #15", "company": COMPANY_HORIZONTE,
     "preset": PRESET_HORIZONTE_CLINICO, "competencia": date(2026, 4, 1),
     "final": FINAL_APPROVED},
    {"tomador": "Cooperativa Simulada — Demo #16", "company": COMPANY_HORIZONTE,
     "preset": PRESET_HORIZONTE_SUPORTE, "competencia": date(2026, 3, 1),
     "valor": Decimal("2100.00"), "final": FINAL_APPROVED},

    # --- Estação (2) — histórico de empresa inativa ---
    {"tomador": "Comércio Modelo Ltda. — Demo #17", "company": COMPANY_ESTACAO,
     "preset": PRESET_ESTACAO_ENCERRADO, "competencia": date(2025, 6, 1),
     "final": FINAL_APPROVED},
    {"tomador": "Associação Exemplo — Demo #18", "company": COMPANY_ESTACAO,
     "preset": PRESET_ESTACAO_ENCERRADO, "competencia": date(2025, 5, 1),
     "final": FINAL_RETURNED, "motivo": MOTIVO_REVEJA},
]

# --- Resíduos legados conhecidos ------------------------------------------
# Consolidados por inventário somente leitura do db.sqlite3 local. Removidos
# apenas em ``--reset --yes`` por IGUALDADE EXATA (nunca substring). A lista
# deve ser reconferida antes de cada implementação, pois o banco pode mudar.
# ``contador.demo`` NÃO entra aqui: pertence ao catálogo e é recriado.
LEGACY_USERNAMES = [
    "chromec.cliente",
    "chromec.cliente.b",
    "chromec.contador.simples",
    "chromec.superuser",
    "cliente.alheio.fable",
    "cliente.chrome",
    "cliente.chrome.outra",
    "cliente.chromeqa",
    "cliente.demo",
    "cliente.fable",
    "cliente.sem.vinculo",
    "contador.chrome",
    "contador.chromeqa",
    "contador.fable",
    "contador.sem.super",
]

LEGACY_COMPANY_NAMES = [
    "Auditoria Fable Ltda",
    "Chrome C Empresa A",
    "Chrome C Empresa B",
    "Empresa Chrome",
    "Empresa Chrome Outra",
    "Empresa Chrome QA",
    "Empresa Demonstracao",
    "Outra Empresa Auditoria",
]
