"""Testes das regras de domínio e de serviço das solicitações de emissão.

``DomainTransitionTests`` não toca no banco: exercita apenas ``domain.py``.
``ServiceTransitionTests`` cobre ``services.py``, incluindo a persistência do
histórico (``ReviewEvent``). Testes de telas entram em etapas seguintes.
"""
from django.test import SimpleTestCase, TestCase

from apps.accounts.models import User
from apps.companies.models import Company
from apps.presets.models import Preset
from apps.service_requests import services
from apps.service_requests.domain import (
    Action,
    InvalidTransition,
    MissingReviewNote,
    Status,
    can_transition,
    next_status,
)
from apps.service_requests.models import EmissionRequest, ReviewEvent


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


class ServiceTransitionTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(
            name="Empresa Exemplo", cnpj="00.000.000/0000-00"
        )
        self.preset = Preset.objects.create(
            company=self.company,
            name="Serviço padrão",
            service_description="Descrição fictícia",
            allow_edit_valor=True,
        )
        self.client_user = User.objects.create_user(
            username="cliente.exemplo",
            email="cliente.exemplo@example.invalid",
            password="senha-segura-123",
        )
        self.accountant = User.objects.create_user(
            username="contador.exemplo",
            email="contador.exemplo@example.invalid",
            password="senha-segura-123",
            role=User.Role.ACCOUNTANT,
        )
        # Criação direta (não via create_and_submit) para isolar o
        # comportamento de transição a partir de um estado específico —
        # company e os 4 snapshots são informados explicitamente porque a
        # migração 0002 os tornou obrigatórios (ver AGENTS.md/§21.1 do plano).
        self.request = EmissionRequest.objects.create(
            company=self.company,
            preset=self.preset,
            preset_name=self.preset.name,
            service_description=self.preset.service_description,
            allow_edit_valor_snapshot=self.preset.allow_edit_valor,
            allow_edit_complemento_snapshot=self.preset.allow_edit_complemento,
            created_by=self.client_user,
            tomador="Tomador Exemplo",
            valor="100.00",
            competencia="2026-07-01",
        )

    def test_submit_creates_review_event_with_action(self):
        services.submit(self.request, self.client_user)

        self.assertEqual(self.request.status, Status.AGUARDANDO_REVISAO)
        events = list(ReviewEvent.objects.filter(request=self.request))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].action, Action.SUBMITTED)
        self.assertEqual(events[0].actor, self.client_user)

    def test_return_for_fix_rejects_empty_note(self):
        services.submit(self.request, self.client_user)
        with self.assertRaises(MissingReviewNote):
            services.return_for_fix(self.request, self.accountant, "")

    def test_return_for_fix_rejects_whitespace_only_note(self):
        services.submit(self.request, self.client_user)
        with self.assertRaises(MissingReviewNote):
            services.return_for_fix(self.request, self.accountant, "   ")

    def test_return_for_fix_persists_note_and_event(self):
        services.submit(self.request, self.client_user)
        services.return_for_fix(
            self.request, self.accountant, "Falta detalhar o serviço prestado."
        )

        self.request.refresh_from_db()
        self.assertEqual(self.request.status, Status.DEVOLVIDA)
        self.assertEqual(
            self.request.review_note, "Falta detalhar o serviço prestado."
        )
        event = ReviewEvent.objects.get(
            request=self.request, action=Action.RETURNED
        )
        self.assertEqual(event.actor, self.accountant)
        self.assertEqual(event.note, "Falta detalhar o serviço prestado.")

    def test_request_company_matches_preset_company_at_creation(self):
        self.assertEqual(self.request.company, self.company)

    def test_resubmit_after_return_clears_review_note_but_keeps_it_in_event(self):
        services.submit(self.request, self.client_user)
        services.return_for_fix(self.request, self.accountant, "Falta complemento.")
        services.submit(self.request, self.client_user)

        self.request.refresh_from_db()
        self.assertEqual(self.request.status, Status.AGUARDANDO_REVISAO)
        self.assertEqual(self.request.review_note, "")
        returned_event = ReviewEvent.objects.get(
            request=self.request, action=Action.RETURNED
        )
        self.assertEqual(returned_event.note, "Falta complemento.")
