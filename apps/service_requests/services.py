"""Orquestração das transições de estado das solicitações.

Aplica as regras de :mod:`apps.service_requests.domain`, persiste a mudança e
registra o histórico (``ReviewEvent``). As views chamam estas funções em vez de
manipular o estado diretamente.
"""
from __future__ import annotations

from django.db import transaction

from apps.service_requests.domain import Action, MissingReviewNote, next_status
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
