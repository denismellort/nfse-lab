"""Jornada de revisão do contador: acesso, fila, detalhe, aprovar, devolver.

Reaproveita os helpers ``make_company``/``make_preset``/``make_client`` de
:mod:`apps.service_requests.tests_client_views` e
``make_accountant``/``make_client_user``/``make_plain_accountant`` de
:mod:`apps.accounts.tests_auth` em vez de duplicá-los.
"""
import itertools

from django.test import Client, TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.accounts.tests_auth import (
    make_accountant,
    make_client_user,
    make_plain_accountant,
)
from apps.service_requests import services
from apps.service_requests.domain import Action, Status
from apps.service_requests.models import EmissionRequest, ReviewEvent
from apps.service_requests.tests_client_views import (
    make_company,
    make_client,
    make_preset,
)

_client_usernames = itertools.count()


def make_reviewable_request(company=None, preset=None, actor=None, **kwargs):
    company = company or make_company()
    preset = preset or make_preset(company)
    actor = actor or make_client(
        f"cliente.revisao.{next(_client_usernames)}", company
    )
    defaults = dict(tomador="Tomador", competencia="2026-07-01", valor="100.00")
    defaults.update(kwargs)
    return services.create_and_submit(preset, actor, **defaults)


def make_superuser_with_role(username, role):
    """Cria um usuário staff+superuser com ``role`` explícito.

    ``create_superuser`` força ``role=ACCOUNTANT``; para o caso de borda de
    "superusuário com papel incoerente" é preciso escrever o registro
    diretamente com ``create_user``.
    """
    return User.objects.create_user(
        username=username,
        email=f"{username}@example.invalid",
        password="senha-segura-123",
        is_staff=True,
        is_superuser=True,
        role=role,
    )


class ReviewAccessTests(TestCase):
    def setUp(self):
        self.company = make_company()
        self.emission_request = make_reviewable_request(self.company)

    def _queue_url(self):
        return reverse("review_queue")

    def _detail_url(self):
        return reverse("review_detail", kwargs={"pk": self.emission_request.pk})

    def _approve_url(self):
        return reverse("review_approve", kwargs={"pk": self.emission_request.pk})

    def _return_url(self):
        return reverse("review_return", kwargs={"pk": self.emission_request.pk})

    def test_anonymous_is_redirected_to_login_on_every_route(self):
        response = self.client.get(self._queue_url())
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

        response = self.client.get(self._detail_url())
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

        response = self.client.post(self._approve_url())
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

        response = self.client.post(self._return_url(), {"motivo": "Motivo."})
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_client_gets_403_on_every_route(self):
        self.client.force_login(make_client_user(username="cliente.revisao.403"))
        self.assertEqual(self.client.get(self._queue_url()).status_code, 403)
        self.assertEqual(self.client.get(self._detail_url()).status_code, 403)
        self.assertEqual(self.client.post(self._approve_url()).status_code, 403)
        self.assertEqual(
            self.client.post(self._return_url(), {"motivo": "Motivo."}).status_code,
            403,
        )

    def test_accountant_without_superuser_gets_403_on_every_route(self):
        self.client.force_login(make_plain_accountant())
        self.assertEqual(self.client.get(self._queue_url()).status_code, 403)
        self.assertEqual(self.client.get(self._detail_url()).status_code, 403)
        self.assertEqual(self.client.post(self._approve_url()).status_code, 403)
        self.assertEqual(
            self.client.post(self._return_url(), {"motivo": "Motivo."}).status_code,
            403,
        )

    def test_superuser_with_client_role_gets_403(self):
        incoherent = make_superuser_with_role(
            "superuser.cliente", User.Role.CLIENT
        )
        self.client.force_login(incoherent)
        self.assertEqual(self.client.get(self._queue_url()).status_code, 403)
        self.assertEqual(self.client.get(self._detail_url()).status_code, 403)

    def test_authorized_accountant_reaches_queue_and_detail(self):
        self.client.force_login(make_accountant())
        self.assertEqual(self.client.get(self._queue_url()).status_code, 200)
        self.assertEqual(self.client.get(self._detail_url()).status_code, 200)

    def test_nav_shows_queue_link_only_for_authorized_backoffice(self):
        self.client.force_login(make_accountant())
        response = self.client.get(self._queue_url())
        self.assertContains(response, reverse("review_queue"))

        self.client.logout()
        self.client.force_login(make_client_user(username="cliente.nav"))
        response = self.client.get(reverse("client_home"))
        self.assertNotContains(response, reverse("review_queue"))


class ReviewQueueTests(TestCase):
    def setUp(self):
        self.company_a = make_company("Empresa A")
        self.company_b = make_company("Empresa B")
        self.accountant = make_accountant()
        self.client.force_login(self.accountant)

    def test_queue_shows_only_aguardando_revisao(self):
        pending = make_reviewable_request(self.company_a)
        approved = make_reviewable_request(self.company_a)
        services.approve(approved, self.accountant)
        returned = make_reviewable_request(self.company_a)
        services.return_for_fix(returned, self.accountant, "Motivo.")

        response = self.client.get(reverse("review_queue"))
        results = list(response.context["requests"])
        self.assertEqual(results, [pending])

    def test_queue_does_not_show_rascunho(self):
        company = self.company_a
        preset = make_preset(company)
        user = make_client("cliente.rascunho", company)
        draft = EmissionRequest.objects.create(
            company=company,
            preset=preset,
            preset_name=preset.name,
            service_description=preset.service_description,
            allow_edit_valor_snapshot=preset.allow_edit_valor,
            allow_edit_complemento_snapshot=preset.allow_edit_complemento,
            created_by=user,
            tomador="Rascunho",
            valor="10.00",
            competencia="2026-07-01",
            status=Status.RASCUNHO,
        )
        response = self.client.get(reverse("review_queue"))
        self.assertNotIn(draft, list(response.context["requests"]))

    def test_queue_shows_requests_from_different_companies(self):
        request_a = make_reviewable_request(self.company_a)
        request_b = make_reviewable_request(self.company_b)
        response = self.client.get(reverse("review_queue"))
        results = list(response.context["requests"])
        self.assertIn(request_a, results)
        self.assertIn(request_b, results)

    def test_queue_orders_from_oldest_to_newest(self):
        first = make_reviewable_request(self.company_a, tomador="Primeiro")
        second = make_reviewable_request(self.company_a, tomador="Segundo")
        response = self.client.get(reverse("review_queue"))
        results = list(response.context["requests"])
        self.assertEqual(results, [first, second])

    def test_queue_shows_snapshot_not_current_preset_name(self):
        preset = make_preset(self.company_a, name="Nome original")
        emission_request = make_reviewable_request(self.company_a, preset=preset)
        preset.name = "Nome alterado depois"
        preset.save(update_fields=["name"])

        response = self.client.get(reverse("review_queue"))
        self.assertContains(response, "Nome original")
        self.assertNotContains(response, "Nome alterado depois")

    def test_company_filter_works(self):
        request_a = make_reviewable_request(self.company_a)
        make_reviewable_request(self.company_b)

        response = self.client.get(
            reverse("review_queue"), {"empresa": self.company_a.pk}
        )
        results = list(response.context["requests"])
        self.assertEqual(results, [request_a])

    def test_invalid_company_filter_does_not_500(self):
        make_reviewable_request(self.company_a)
        response = self.client.get(
            reverse("review_queue"), {"empresa": "nao-numerico"}
        )
        self.assertEqual(response.status_code, 200)

    def test_pagination_is_stable_and_preserves_filter(self):
        for index in range(12):
            make_reviewable_request(self.company_a, tomador=f"Tomador {index}")
        make_reviewable_request(self.company_b)

        response = self.client.get(
            reverse("review_queue"), {"empresa": self.company_a.pk}
        )
        page_one = list(response.context["requests"])
        self.assertEqual(len(page_one), 10)
        for emission_request in page_one:
            self.assertEqual(emission_request.company, self.company_a)

        second_page = self.client.get(
            reverse("review_queue"), {"empresa": self.company_a.pk, "page": 2}
        )
        page_two = list(second_page.context["requests"])
        self.assertEqual(len(page_two), 2)
        self.assertContains(response, f"empresa={self.company_a.pk}")

    def test_get_never_alters_state(self):
        emission_request = make_reviewable_request(self.company_a)
        updated_before = emission_request.updated_at
        self.client.get(reverse("review_queue"))
        self.client.get(
            reverse("review_detail", kwargs={"pk": emission_request.pk})
        )
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.AGUARDANDO_REVISAO)
        self.assertEqual(emission_request.updated_at, updated_before)

    def test_empty_queue_shows_controlled_message(self):
        response = self.client.get(reverse("review_queue"))
        self.assertContains(response, "Nenhuma solicitação aguardando revisão")


class ReviewDetailTests(TestCase):
    def setUp(self):
        self.company = make_company()
        self.accountant = make_accountant()
        self.client.force_login(self.accountant)

    def test_detail_shows_required_data(self):
        emission_request = make_reviewable_request(
            self.company, tomador="Tomador Detalhe", complemento="Nota"
        )
        response = self.client.get(
            reverse("review_detail", kwargs={"pk": emission_request.pk})
        )
        self.assertContains(response, self.company.name)
        self.assertContains(response, emission_request.preset_name)
        self.assertContains(response, "Tomador Detalhe")
        self.assertContains(response, "R$ 100,00")
        self.assertContains(response, emission_request.created_by.get_username())

    def test_detail_shows_fiscal_disclaimer(self):
        emission_request = make_reviewable_request(self.company)
        response = self.client.get(
            reverse("review_detail", kwargs={"pk": emission_request.pk})
        )
        self.assertContains(response, "DOCUMENTO SEM VALOR FISCAL")

    def test_detail_shows_history_in_order_with_actor(self):
        emission_request = make_reviewable_request(self.company)
        services.return_for_fix(emission_request, self.accountant, "Falta detalhar.")
        response = self.client.get(
            reverse("review_detail", kwargs={"pk": emission_request.pk})
        )
        events = response.context["events"]
        self.assertEqual([event["action"] for event in events][:2], [
            "Enviada para revisão",
            "Devolvida para correção",
        ])
        self.assertEqual(events[1]["actor"], self.accountant)
        self.assertEqual(events[1]["note"], "Falta detalhar.")

    def test_review_note_shown_when_present(self):
        emission_request = make_reviewable_request(self.company)
        services.return_for_fix(emission_request, self.accountant, "Falta detalhar.")
        response = self.client.get(
            reverse("review_detail", kwargs={"pk": emission_request.pk})
        )
        self.assertContains(response, "Falta detalhar.")

    def test_detail_stays_visible_after_approval_without_actions(self):
        emission_request = make_reviewable_request(self.company)
        services.approve(emission_request, self.accountant)
        response = self.client.get(
            reverse("review_detail", kwargs={"pk": emission_request.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["can_review"])
        self.assertNotContains(response, ">Aprovar<")
        self.assertNotContains(response, ">Devolver para correção<")

    def test_detail_stays_visible_after_return_without_actions(self):
        emission_request = make_reviewable_request(self.company)
        services.return_for_fix(emission_request, self.accountant, "Motivo.")
        response = self.client.get(
            reverse("review_detail", kwargs={"pk": emission_request.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["can_review"])
        self.assertNotContains(response, ">Aprovar<")

    def test_detail_shows_only_preset_snapshot_not_current_preset(self):
        preset = make_preset(
            self.company,
            name="Nome original",
            service_description="Descrição original",
        )
        emission_request = make_reviewable_request(self.company, preset=preset)
        preset.name = "Nome alterado depois"
        preset.service_description = "Descrição alterada depois"
        preset.save(update_fields=["name", "service_description"])

        response = self.client.get(
            reverse("review_detail", kwargs={"pk": emission_request.pk})
        )
        self.assertContains(response, "Nome original")
        self.assertContains(response, "Descrição original")
        self.assertNotContains(response, "Nome alterado depois")
        self.assertNotContains(response, "Descrição alterada depois")


class ReviewApproveTests(TestCase):
    def setUp(self):
        self.company = make_company()
        self.accountant = make_accountant()
        self.client.force_login(self.accountant)

    def _approve(self, emission_request):
        return self.client.post(
            reverse("review_approve", kwargs={"pk": emission_request.pk})
        )

    def test_get_is_not_allowed_and_does_not_alter_state(self):
        emission_request = make_reviewable_request(self.company)
        response = self.client.get(
            reverse("review_approve", kwargs={"pk": emission_request.pk})
        )
        self.assertEqual(response.status_code, 405)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.AGUARDANDO_REVISAO)

    def test_valid_post_approves_with_single_event_and_actor(self):
        emission_request = make_reviewable_request(self.company, tomador="Original")
        response = self._approve(emission_request)
        self.assertRedirects(
            response,
            reverse("review_detail", kwargs={"pk": emission_request.pk}),
        )
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.APROVADA)
        self.assertEqual(emission_request.tomador, "Original")
        events = ReviewEvent.objects.filter(
            request=emission_request, action=Action.APPROVED
        )
        self.assertEqual(events.count(), 1)
        self.assertEqual(events.first().actor, self.accountant)

    def test_repeated_approval_is_controlled_without_extra_event(self):
        emission_request = make_reviewable_request(self.company)
        self._approve(emission_request)
        events_before = ReviewEvent.objects.filter(request=emission_request).count()

        response = self._approve(emission_request)
        self.assertNotEqual(response.status_code, 500)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.APROVADA)
        self.assertEqual(
            ReviewEvent.objects.filter(request=emission_request).count(),
            events_before,
        )

    def test_approving_devolvida_is_rejected(self):
        emission_request = make_reviewable_request(self.company)
        services.return_for_fix(emission_request, self.accountant, "Motivo.")
        events_before = ReviewEvent.objects.filter(request=emission_request).count()

        response = self._approve(emission_request)
        self.assertNotEqual(response.status_code, 500)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.DEVOLVIDA)
        self.assertEqual(
            ReviewEvent.objects.filter(request=emission_request).count(),
            events_before,
        )

    def test_approving_rascunho_is_rejected(self):
        preset = make_preset(self.company)
        user = make_client("cliente.aprovar.rascunho", self.company)
        draft = EmissionRequest.objects.create(
            company=self.company,
            preset=preset,
            preset_name=preset.name,
            service_description=preset.service_description,
            allow_edit_valor_snapshot=preset.allow_edit_valor,
            allow_edit_complemento_snapshot=preset.allow_edit_complemento,
            created_by=user,
            tomador="Rascunho",
            valor="10.00",
            competencia="2026-07-01",
            status=Status.RASCUNHO,
        )
        response = self._approve(draft)
        self.assertNotEqual(response.status_code, 500)
        draft.refresh_from_db()
        self.assertEqual(draft.status, Status.RASCUNHO)
        self.assertEqual(ReviewEvent.objects.filter(request=draft).count(), 0)


class ReviewReturnTests(TestCase):
    def setUp(self):
        self.company = make_company()
        self.accountant = make_accountant()
        self.client.force_login(self.accountant)

    def _return(self, emission_request, motivo="Falta detalhar."):
        return self.client.post(
            reverse("review_return", kwargs={"pk": emission_request.pk}),
            {"motivo": motivo},
        )

    def test_get_is_not_allowed_and_does_not_alter_state(self):
        emission_request = make_reviewable_request(self.company)
        response = self.client.get(
            reverse("review_return", kwargs={"pk": emission_request.pk})
        )
        self.assertEqual(response.status_code, 405)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.AGUARDANDO_REVISAO)

    def test_empty_motivo_is_rejected(self):
        emission_request = make_reviewable_request(self.company)
        response = self._return(emission_request, motivo="")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["return_form"].errors)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.AGUARDANDO_REVISAO)
        self.assertEqual(
            ReviewEvent.objects.filter(request=emission_request).count(), 1
        )

    def test_whitespace_only_motivo_is_rejected(self):
        emission_request = make_reviewable_request(self.company)
        response = self._return(emission_request, motivo="   ")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["return_form"].errors)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.AGUARDANDO_REVISAO)
        self.assertEqual(emission_request.review_note, "")

    def test_valid_post_returns_with_note_and_single_event(self):
        emission_request = make_reviewable_request(self.company)
        response = self._return(emission_request, motivo="Falta detalhar o serviço.")
        self.assertRedirects(
            response,
            reverse("review_detail", kwargs={"pk": emission_request.pk}),
        )
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.DEVOLVIDA)
        self.assertEqual(
            emission_request.review_note, "Falta detalhar o serviço."
        )
        events = ReviewEvent.objects.filter(
            request=emission_request, action=Action.RETURNED
        )
        self.assertEqual(events.count(), 1)
        self.assertEqual(events.first().actor, self.accountant)
        self.assertEqual(events.first().note, "Falta detalhar o serviço.")

    def test_repeated_return_is_controlled_without_extra_event(self):
        emission_request = make_reviewable_request(self.company)
        self._return(emission_request)
        events_before = ReviewEvent.objects.filter(request=emission_request).count()

        response = self._return(emission_request, motivo="Outro motivo.")
        self.assertNotEqual(response.status_code, 500)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.DEVOLVIDA)
        self.assertEqual(
            ReviewEvent.objects.filter(request=emission_request).count(),
            events_before,
        )

    def test_returning_aprovada_is_rejected(self):
        emission_request = make_reviewable_request(self.company)
        services.approve(emission_request, self.accountant)
        events_before = ReviewEvent.objects.filter(request=emission_request).count()

        response = self._return(emission_request)
        self.assertNotEqual(response.status_code, 500)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.APROVADA)
        self.assertEqual(
            ReviewEvent.objects.filter(request=emission_request).count(),
            events_before,
        )

    def test_returning_rascunho_is_rejected(self):
        preset = make_preset(self.company)
        user = make_client("cliente.devolver.rascunho", self.company)
        draft = EmissionRequest.objects.create(
            company=self.company,
            preset=preset,
            preset_name=preset.name,
            service_description=preset.service_description,
            allow_edit_valor_snapshot=preset.allow_edit_valor,
            allow_edit_complemento_snapshot=preset.allow_edit_complemento,
            created_by=user,
            tomador="Rascunho",
            valor="10.00",
            competencia="2026-07-01",
            status=Status.RASCUNHO,
        )
        response = self._return(draft)
        self.assertNotEqual(response.status_code, 500)
        draft.refresh_from_db()
        self.assertEqual(draft.status, Status.RASCUNHO)
        self.assertEqual(ReviewEvent.objects.filter(request=draft).count(), 0)


class ReturnMotivoLengthTests(TestCase):
    """``ReturnForFixForm.motivo`` aceita até 2000 caracteres."""

    def setUp(self):
        self.company = make_company()
        self.accountant = make_accountant()
        self.client.force_login(self.accountant)

    def _return(self, emission_request, motivo):
        return self.client.post(
            reverse("review_return", kwargs={"pk": emission_request.pk}),
            {"motivo": motivo},
        )

    def test_motivo_with_exactly_2000_chars_is_valid(self):
        emission_request = make_reviewable_request(self.company)
        motivo = "a" * 2000
        response = self._return(emission_request, motivo)
        self.assertRedirects(
            response,
            reverse("review_detail", kwargs={"pk": emission_request.pk}),
        )
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.DEVOLVIDA)
        self.assertEqual(emission_request.review_note, motivo)

    def test_motivo_with_2001_chars_is_rejected(self):
        emission_request = make_reviewable_request(self.company)
        motivo = "a" * 2001
        response = self._return(emission_request, motivo)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["return_form"].errors)

    def test_rejection_does_not_alter_status(self):
        emission_request = make_reviewable_request(self.company)
        self._return(emission_request, "a" * 2001)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.AGUARDANDO_REVISAO)

    def test_rejection_does_not_alter_review_note(self):
        emission_request = make_reviewable_request(self.company)
        self._return(emission_request, "a" * 2001)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.review_note, "")

    def test_rejection_creates_no_review_event(self):
        emission_request = make_reviewable_request(self.company)
        events_before = ReviewEvent.objects.filter(request=emission_request).count()
        self._return(emission_request, "a" * 2001)
        self.assertEqual(
            ReviewEvent.objects.filter(request=emission_request).count(),
            events_before,
        )

    def test_textarea_renders_maxlength(self):
        emission_request = make_reviewable_request(self.company)
        response = self.client.get(
            reverse("review_detail", kwargs={"pk": emission_request.pk})
        )
        self.assertContains(response, 'maxlength="2000"')


class StaleStateTests(TestCase):
    """Ações concorrentes/repetidas nunca deixam evento parcial ou 500."""

    def setUp(self):
        self.company = make_company()
        self.accountant = make_accountant()
        self.client.force_login(self.accountant)

    def test_approve_then_return_is_rejected(self):
        emission_request = make_reviewable_request(self.company)
        self.client.post(
            reverse("review_approve", kwargs={"pk": emission_request.pk})
        )
        events_before = ReviewEvent.objects.filter(request=emission_request).count()

        response = self.client.post(
            reverse("review_return", kwargs={"pk": emission_request.pk}),
            {"motivo": "Tarde demais."},
        )
        self.assertNotEqual(response.status_code, 500)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.APROVADA)
        self.assertEqual(
            ReviewEvent.objects.filter(request=emission_request).count(),
            events_before,
        )

    def test_return_then_approve_is_rejected(self):
        emission_request = make_reviewable_request(self.company)
        self.client.post(
            reverse("review_return", kwargs={"pk": emission_request.pk}),
            {"motivo": "Motivo."},
        )
        events_before = ReviewEvent.objects.filter(request=emission_request).count()

        response = self.client.post(
            reverse("review_approve", kwargs={"pk": emission_request.pk})
        )
        self.assertNotEqual(response.status_code, 500)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.DEVOLVIDA)
        self.assertEqual(
            ReviewEvent.objects.filter(request=emission_request).count(),
            events_before,
        )


class CsrfRealProtectionReviewTests(TestCase):
    """Prova a proteção CSRF real nos dois endpoints mutáveis do contador."""

    def setUp(self):
        self.company = make_company()
        self.accountant = make_accountant()
        self.csrf_client = Client(enforce_csrf_checks=True)

    def _get_csrf_token(self, url):
        response = self.csrf_client.get(url)
        return response.cookies["csrftoken"].value

    def test_approve_without_token_is_forbidden(self):
        emission_request = make_reviewable_request(self.company)
        self.csrf_client.force_login(self.accountant)
        response = self.csrf_client.post(
            reverse("review_approve", kwargs={"pk": emission_request.pk})
        )
        self.assertEqual(response.status_code, 403)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.AGUARDANDO_REVISAO)
        self.assertEqual(
            ReviewEvent.objects.filter(request=emission_request).count(), 1
        )

    def test_approve_with_valid_token_succeeds(self):
        emission_request = make_reviewable_request(self.company)
        self.csrf_client.force_login(self.accountant)
        url = reverse("review_detail", kwargs={"pk": emission_request.pk})
        token = self._get_csrf_token(url)
        response = self.csrf_client.post(
            reverse("review_approve", kwargs={"pk": emission_request.pk}),
            {"csrfmiddlewaretoken": token},
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 302)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.APROVADA)

    def test_return_without_token_is_forbidden(self):
        emission_request = make_reviewable_request(self.company)
        self.csrf_client.force_login(self.accountant)
        response = self.csrf_client.post(
            reverse("review_return", kwargs={"pk": emission_request.pk}),
            {"motivo": "Motivo."},
        )
        self.assertEqual(response.status_code, 403)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.AGUARDANDO_REVISAO)
        self.assertEqual(emission_request.review_note, "")
        self.assertEqual(
            ReviewEvent.objects.filter(request=emission_request).count(), 1
        )

    def test_return_with_valid_token_succeeds(self):
        emission_request = make_reviewable_request(self.company)
        self.csrf_client.force_login(self.accountant)
        url = reverse("review_detail", kwargs={"pk": emission_request.pk})
        token = self._get_csrf_token(url)
        response = self.csrf_client.post(
            reverse("review_return", kwargs={"pk": emission_request.pk}),
            {"motivo": "Motivo real.", "csrfmiddlewaretoken": token},
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 302)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.DEVOLVIDA)
        self.assertEqual(emission_request.review_note, "Motivo real.")
