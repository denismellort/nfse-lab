"""Testes das regras de domínio (máquina de estados das solicitações).

Não tocam no banco: exercitam apenas ``domain.py``. Testes das telas e da
persistência entram em etapas seguintes.
"""
from django.test import SimpleTestCase

from apps.service_requests.domain import (
    Action,
    InvalidTransition,
    Status,
    can_transition,
    next_status,
)


class DomainTransitionTests(SimpleTestCase):
    def test_submit_from_rascunho_goes_to_review(self):
        self.assertEqual(
            next_status(Status.RASCUNHO, Action.SUBMITTED),
            Status.AGUARDANDO_REVISAO,
        )

    def test_resubmit_from_devolvida_goes_to_review(self):
        self.assertEqual(
            next_status(Status.DEVOLVIDA, Action.SUBMITTED),
            Status.AGUARDANDO_REVISAO,
        )

    def test_approve_from_review_goes_to_aprovada(self):
        self.assertEqual(
            next_status(Status.AGUARDANDO_REVISAO, Action.APPROVED),
            Status.APROVADA,
        )

    def test_return_from_review_goes_to_devolvida(self):
        self.assertEqual(
            next_status(Status.AGUARDANDO_REVISAO, Action.RETURNED),
            Status.DEVOLVIDA,
        )

    def test_cannot_approve_a_draft(self):
        with self.assertRaises(InvalidTransition):
            next_status(Status.RASCUNHO, Action.APPROVED)

    def test_cannot_approve_an_already_approved_request(self):
        with self.assertRaises(InvalidTransition):
            next_status(Status.APROVADA, Action.APPROVED)

    def test_cannot_return_a_draft(self):
        with self.assertRaises(InvalidTransition):
            next_status(Status.RASCUNHO, Action.RETURNED)

    def test_can_transition_reports_true_for_valid(self):
        self.assertTrue(can_transition(Status.AGUARDANDO_REVISAO, Action.APPROVED))

    def test_can_transition_reports_false_for_invalid(self):
        self.assertFalse(can_transition(Status.APROVADA, Action.RETURNED))
