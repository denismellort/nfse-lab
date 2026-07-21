"""Teste E2E do fluxo cruzado completo, via rotas reais (Django test client).

Cenário de negócio: o cliente cria e envia uma solicitação; o contador a
devolve com um motivo; o cliente vê o motivo, corrige o campo permitido pelo
snapshot e reenvia; o contador aprova. Ao final, confirma-se a sequência
exata de eventos (SUBMITTED, RETURNED, SUBMITTED, APPROVED), os atores, a
limpeza de ``review_note``, a preservação do motivo no evento RETURNED e a
estabilidade de ``company``/snapshot do início ao fim.

Preparação mínima (empresa, preset, usuários) usa os helpers existentes; toda
transição de estado do fluxo principal passa pelas rotas reais de
criação/correção/aprovação/devolução, nunca pelos serviços diretamente.
"""
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.accounts.tests_auth import make_accountant
from apps.service_requests.domain import Action, Status
from apps.service_requests.models import EmissionRequest, ReviewEvent
from apps.service_requests.tests_client_views import make_client, make_company, make_preset


class CrossFlowEndToEndTests(TestCase):
    """Enviar → devolver → corrigir e reenviar → aprovar, ponta a ponta."""

    def setUp(self):
        self.company = make_company("Empresa Fluxo Cruzado")
        self.preset = make_preset(
            self.company,
            name="Preset fluxo cruzado",
            service_description="Consultoria fictícia para o fluxo cruzado.",
            allow_edit_valor=True,
            allow_edit_complemento=False,
        )
        self.client_user = make_client("cliente.fluxo.cruzado", self.company)
        self.accountant = make_accountant("contador.fluxo.cruzado")

    def _login(self, username, password="senha-segura-123"):
        response = self.client.post(
            reverse("login"), {"username": username, "password": password}
        )
        self.assertEqual(response.status_code, 302)

    def _logout(self):
        response = self.client.post(reverse("logout"))
        self.assertEqual(response.status_code, 302)

    def test_full_cross_flow_submit_return_fix_approve(self):
        # ---- FASE 1 — CLIENT cria e envia -----------------------------
        self._login("cliente.fluxo.cruzado")

        choice_response = self.client.get(reverse("client_preset_choice"))
        self.assertEqual(choice_response.status_code, 200)
        self.assertIn(self.preset, list(choice_response.context["presets"]))

        create_url = reverse(
            "client_request_create", kwargs={"preset_pk": self.preset.pk}
        )
        create_response = self.client.post(
            create_url,
            {
                "tomador": "Tomador inicial",
                "competencia": "2026-07-01",
                "valor": "100.00",
            },
        )
        emission_request = EmissionRequest.objects.get()
        detail_url = reverse(
            "client_request_detail", kwargs={"pk": emission_request.pk}
        )
        self.assertRedirects(create_response, detail_url)

        self.assertEqual(emission_request.status, Status.AGUARDANDO_REVISAO)
        self.assertEqual(emission_request.company, self.company)
        self.assertEqual(emission_request.preset_name, self.preset.name)
        self.assertEqual(
            emission_request.service_description, self.preset.service_description
        )
        self.assertTrue(emission_request.allow_edit_valor_snapshot)
        self.assertFalse(emission_request.allow_edit_complemento_snapshot)

        events = list(
            ReviewEvent.objects.filter(request=emission_request).order_by("created_at")
        )
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].action, Action.SUBMITTED)
        self.assertEqual(events[0].actor, self.client_user)

        self._logout()

        # ---- FASE 2 — ACCOUNTANT devolve com motivo -------------------
        self._login("contador.fluxo.cruzado")

        queue_response = self.client.get(reverse("review_queue"))
        self.assertIn(emission_request, list(queue_response.context["requests"]))

        review_detail_url = reverse(
            "review_detail", kwargs={"pk": emission_request.pk}
        )
        review_approve_url = reverse(
            "review_approve", kwargs={"pk": emission_request.pk}
        )
        review_return_url = reverse(
            "review_return", kwargs={"pk": emission_request.pk}
        )
        detail_response = self.client.get(review_detail_url)
        self.assertEqual(detail_response.status_code, 200)

        # GET nunca altera estado, mesmo nas URLs de ação.
        self.assertEqual(self.client.get(review_approve_url).status_code, 405)
        self.assertEqual(self.client.get(review_return_url).status_code, 405)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.AGUARDANDO_REVISAO)

        return_response = self.client.post(
            review_return_url, {"motivo": "Falta detalhar o serviço prestado."}
        )
        self.assertRedirects(return_response, review_detail_url)

        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.DEVOLVIDA)
        self.assertEqual(
            emission_request.review_note, "Falta detalhar o serviço prestado."
        )
        events = list(
            ReviewEvent.objects.filter(request=emission_request).order_by("created_at")
        )
        self.assertEqual(len(events), 2)
        self.assertEqual(events[1].action, Action.RETURNED)
        self.assertEqual(events[1].actor, self.accountant)
        self.assertEqual(events[1].note, "Falta detalhar o serviço prestado.")

        self._logout()

        # ---- FASE 3 — CLIENT vê o motivo, corrige e reenvia -----------
        self._login("cliente.fluxo.cruzado")

        client_detail_response = self.client.get(detail_url)
        self.assertContains(
            client_detail_response, "Falta detalhar o serviço prestado."
        )
        fix_url = reverse("client_request_fix", kwargs={"pk": emission_request.pk})
        self.assertContains(client_detail_response, fix_url)
        self.assertEqual(len(client_detail_response.context["events"]), 2)

        fix_get_response = self.client.get(fix_url)
        self.assertEqual(fix_get_response.status_code, 200)

        fix_response = self.client.post(
            fix_url,
            {
                "tomador": "Tomador inicial",
                "competencia": "2026-07-01",
                "valor": "250.00",
            },
        )
        self.assertRedirects(fix_response, detail_url)

        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.AGUARDANDO_REVISAO)
        self.assertEqual(emission_request.valor, Decimal("250.00"))
        self.assertEqual(emission_request.complemento, "")
        self.assertEqual(emission_request.review_note, "")

        events = list(
            ReviewEvent.objects.filter(request=emission_request).order_by("created_at")
        )
        self.assertEqual(len(events), 3)
        self.assertEqual(events[2].action, Action.SUBMITTED)
        self.assertEqual(events[2].actor, self.client_user)
        # Motivo da devolução anterior permanece no histórico, mesmo após o reenvio.
        self.assertEqual(events[1].note, "Falta detalhar o serviço prestado.")

        self._logout()

        # ---- FASE 4 — ACCOUNTANT aprova --------------------------------
        self._login("contador.fluxo.cruzado")

        queue_response = self.client.get(reverse("review_queue"))
        self.assertIn(emission_request, list(queue_response.context["requests"]))

        pre_approve_detail = self.client.get(review_detail_url)
        self.assertEqual(len(pre_approve_detail.context["events"]), 3)

        approve_response = self.client.post(review_approve_url)
        self.assertRedirects(approve_response, review_detail_url)

        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.APROVADA)

        events = list(
            ReviewEvent.objects.filter(request=emission_request).order_by("created_at")
        )
        self.assertEqual(len(events), 4)
        self.assertEqual(events[3].action, Action.APPROVED)
        self.assertEqual(events[3].actor, self.accountant)

        final_review_detail = self.client.get(review_detail_url)
        self.assertFalse(final_review_detail.context["can_review"])
        self.assertNotContains(final_review_detail, ">Aprovar<")
        self.assertNotContains(final_review_detail, ">Devolver para correção<")

        queue_after_approval = self.client.get(reverse("review_queue"))
        self.assertNotIn(
            emission_request, list(queue_after_approval.context["requests"])
        )

        # Repetir a aprovação por requisição direta: resposta controlada, sem quinto evento.
        repeat_response = self.client.post(review_approve_url)
        self.assertNotEqual(repeat_response.status_code, 500)
        self.assertEqual(
            ReviewEvent.objects.filter(request=emission_request).count(), 4
        )

        self._logout()

        # ---- FASE 5 — ambos conferem o histórico e o estado final ------
        self._login("cliente.fluxo.cruzado")

        final_client_detail = self.client.get(detail_url)
        self.assertContains(final_client_detail, "Aprovada")
        self.assertContains(final_client_detail, "DOCUMENTO SEM VALOR FISCAL")

        final_events = final_client_detail.context["events"]
        self.assertEqual(
            [event["action"] for event in final_events],
            [
                "Enviada para revisão",
                "Devolvida para correção",
                "Enviada para revisão",
                "Aprovada",
            ],
        )
        self.assertEqual(final_events[0]["actor"], self.client_user)
        self.assertEqual(final_events[1]["actor"], self.accountant)
        self.assertEqual(final_events[2]["actor"], self.client_user)
        self.assertEqual(final_events[3]["actor"], self.accountant)
        self.assertEqual(
            final_events[1]["note"], "Falta detalhar o serviço prestado."
        )
        self.assertEqual(final_events[0]["note"], "")
        self.assertEqual(final_events[2]["note"], "")
        self.assertEqual(final_events[3]["note"], "")

        self._logout()

        # ---- Invariantes finais -----------------------------------------
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.APROVADA)
        self.assertEqual(emission_request.review_note, "")
        self.assertEqual(emission_request.company_id, self.company.id)
        self.assertEqual(emission_request.preset_id, self.preset.id)
        self.assertEqual(emission_request.preset_name, self.preset.name)
        self.assertEqual(
            emission_request.service_description, self.preset.service_description
        )
        self.assertTrue(emission_request.allow_edit_valor_snapshot)
        self.assertFalse(emission_request.allow_edit_complemento_snapshot)
        self.assertEqual(emission_request.created_by, self.client_user)
        self.assertEqual(
            ReviewEvent.objects.filter(request=emission_request).count(), 4
        )
