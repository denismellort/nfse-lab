"""Orquestração das transições de estado das solicitações.

Aplica as regras de :mod:`apps.service_requests.domain`, persiste a mudança e
registra o histórico (``ReviewEvent``). As views chamam estas funções em vez de
manipular o estado diretamente.
"""
from __future__ import annotations

from django.db import transaction

from apps.service_requests.domain import (
    Action,
    InactiveCompany,
    InactivePreset,
    InvalidTransition,
    MissingReviewNote,
    can_edit,
    next_status,
)
from apps.service_requests.models import EmissionRequest, ReviewEvent


@transaction.atomic
def apply_transition(
    request: EmissionRequest,
    action: str,
    actor,
    note: str = "",
) -> EmissionRequest:
    """Aplica ``action`` a ``request``, validando a transição e gravando evento."""
    request.status = next_status(request.status, action)
    if action == Action.RETURNED:
        request.review_note = note
    elif action == Action.SUBMITTED:
        # O motivo da devolução anterior permanece no ReviewEvent RETURNED;
        # o campo vivo é limpo para não sugerir que ainda se aplica.
        request.review_note = ""
    request.save(update_fields=["status", "review_note", "updated_at"])
    ReviewEvent.objects.create(
        request=request, actor=actor, action=action, note=note
    )
    return request


def submit(request: EmissionRequest, actor, note: str = "") -> EmissionRequest:
    """Cliente envia a solicitação para revisão."""
    return apply_transition(request, Action.SUBMITTED, actor, note)


def approve(request: EmissionRequest, actor, note: str = "") -> EmissionRequest:
    """Contador aprova a solicitação."""
    return apply_transition(request, Action.APPROVED, actor, note)


def return_for_fix(request: EmissionRequest, actor, note: str) -> EmissionRequest:
    """Contador devolve a solicitação para correção, com um motivo obrigatório."""
    if not note or not note.strip():
        raise MissingReviewNote(
            "Informe um motivo para devolver a solicitação para correção."
        )
    return apply_transition(request, Action.RETURNED, actor, note)


@transaction.atomic
def create_and_submit(
    preset,
    actor,
    *,
    tomador: str,
    competencia,
    valor=None,
    complemento: str = "",
) -> EmissionRequest:
    """Cliente cria e envia uma solicitação a partir de ``preset``, numa única
    ação atômica: nasce em RASCUNHO e transita para AGUARDANDO_REVISAO com um
    ReviewEvent SUBMITTED.

    ``company`` e o snapshot do preset (nome, descrição e as duas flags de
    editabilidade) são gravados exclusivamente aqui a partir do preset no
    instante da criação — nunca a partir de dados de formulário. Campos
    bloqueados pelo preset são impostos pelo servidor, ignorando qualquer
    valor recebido para eles. Defesa em profundidade: rejeita preset ou
    empresa inativos mesmo que a view já tenha filtrado por isso.
    """
    if not preset.active:
        raise InactivePreset("O preset selecionado não está mais ativo.")
    if not preset.company.active:
        raise InactiveCompany("A empresa do preset está inativa.")

    resolved_valor = valor if preset.allow_edit_valor else preset.default_valor
    resolved_complemento = complemento if preset.allow_edit_complemento else ""

    request = EmissionRequest.objects.create(
        company=preset.company,
        preset=preset,
        preset_name=preset.name,
        service_description=preset.service_description,
        allow_edit_valor_snapshot=preset.allow_edit_valor,
        allow_edit_complemento_snapshot=preset.allow_edit_complemento,
        created_by=actor,
        tomador=tomador,
        valor=resolved_valor,
        competencia=competencia,
        complemento=resolved_complemento or "",
    )
    return submit(request, actor)


@transaction.atomic
def update_and_resubmit(
    emission_request: EmissionRequest,
    actor,
    *,
    tomador: str,
    competencia,
    valor=None,
    complemento: str = "",
) -> EmissionRequest:
    """Cliente corrige uma solicitação DEVOLVIDA (ou ainda RASCUNHO) e reenvia.

    Usa as flags SNAPSHOT da própria solicitação — não as flags atuais do
    preset — para decidir quais campos podem mudar: um preset inativo ou
    alterado depois não bloqueia nem reinterpreta a correção. Campos
    bloqueados pelo snapshot mantêm o valor já gravado. Defesa em
    profundidade: rejeita empresa inativa mesmo que a view já tenha
    filtrado por isso.
    """
    if not can_edit(emission_request.status):
        raise InvalidTransition(
            "Esta solicitação não está mais em um estado editável."
        )
    if not emission_request.company.active:
        raise InactiveCompany("A empresa desta solicitação está inativa.")

    emission_request.tomador = tomador
    emission_request.competencia = competencia
    if emission_request.allow_edit_valor_snapshot:
        emission_request.valor = valor
    if emission_request.allow_edit_complemento_snapshot:
        emission_request.complemento = complemento or ""
    emission_request.save(
        update_fields=["tomador", "competencia", "valor", "complemento", "updated_at"]
    )
    return submit(emission_request, actor)
