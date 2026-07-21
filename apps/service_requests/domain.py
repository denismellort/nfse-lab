"""Regras de domínio das solicitações de emissão.

Mantidas fora das views e dos modelos para permitir reuso e testes diretos.
Este módulo não conhece XML, DPS, XSD ou API fiscal: trata apenas do ciclo de
vida de negócio de uma solicitação no MVP.

Máquina de estados::

    RASCUNHO ──submit──▶ AGUARDANDO_REVISAO
    DEVOLVIDA ──submit──▶ AGUARDANDO_REVISAO
    AGUARDANDO_REVISAO ──approve──▶ APROVADA
    AGUARDANDO_REVISAO ──return──▶ DEVOLVIDA
"""
from __future__ import annotations

from django.db import models


class Status(models.TextChoices):
    RASCUNHO = "RASCUNHO", "Rascunho"
    AGUARDANDO_REVISAO = "AGUARDANDO_REVISAO", "Aguardando revisão"
    APROVADA = "APROVADA", "Aprovada"
    DEVOLVIDA = "DEVOLVIDA", "Devolvida"


class Action(models.TextChoices):
    SUBMITTED = "SUBMITTED", "Enviada para revisão"
    APPROVED = "APPROVED", "Aprovada"
    RETURNED = "RETURNED", "Devolvida para correção"


# (estado de origem, ação) -> estado de destino
TRANSITIONS: dict[tuple[str, str], str] = {
    (Status.RASCUNHO, Action.SUBMITTED): Status.AGUARDANDO_REVISAO,
    (Status.DEVOLVIDA, Action.SUBMITTED): Status.AGUARDANDO_REVISAO,
    (Status.AGUARDANDO_REVISAO, Action.APPROVED): Status.APROVADA,
    (Status.AGUARDANDO_REVISAO, Action.RETURNED): Status.DEVOLVIDA,
}

# Estados em que o cliente ainda pode editar os dados da solicitação.
EDITABLE_STATUSES = {Status.RASCUNHO, Status.DEVOLVIDA}


class InvalidTransition(Exception):
    """Levantada quando uma ação não é permitida a partir do estado atual."""


class MissingReviewNote(Exception):
    """Levantada quando a devolução não informa um motivo real."""


class InactivePreset(Exception):
    """Levantada ao tentar criar uma solicitação a partir de preset inativo."""


class InactiveCompany(Exception):
    """Levantada ao criar ou corrigir uma solicitação de empresa inativa."""


def can_edit(status: str) -> bool:
    """Indica se uma solicitação em ``status`` ainda pode ser editada."""
    return Status(status) in EDITABLE_STATUSES


def can_transition(current: str, action: str) -> bool:
    """Indica se ``action`` é permitida a partir de ``current``."""
    return (Status(current), Action(action)) in TRANSITIONS


def next_status(current: str, action: str) -> str:
    """Retorna o estado resultante de aplicar ``action`` a ``current``.

    Levanta :class:`InvalidTransition` se a transição não for permitida.
    """
    key = (Status(current), Action(action))
    try:
        return TRANSITIONS[key]
    except KeyError as exc:
        raise InvalidTransition(
            f"Ação '{Action(action).label}' não é permitida a partir do estado "
            f"'{Status(current).label}'."
        ) from exc
