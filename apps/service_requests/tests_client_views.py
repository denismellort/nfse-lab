"""Jornada do cliente: acesso, isolamento, adulteração, estados e CSRF real."""
from decimal import Decimal

from django.test import Client, TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.accounts.tests_auth import make_accountant, make_client_user
from apps.companies.models import ClientProfile, Company
from apps.presets.models import Preset
from apps.service_requests import services
from apps.service_requests.domain import Action, Status
from apps.service_requests.models import EmissionRequest, ReviewEvent


def make_company(name="Empresa Exemplo", active=True):
    return Company.objects.create(name=name, cnpj="00.000.000/0000-00", active=active)


def make_preset(company, **kwargs):
    defaults = dict(
        name="Preset padrão",
        service_description="Descrição fictícia do serviço.",
        allow_edit_valor=True,
        allow_edit_complemento=False,
        default_valor=None,
        active=True,
    )
    defaults.update(kwargs)
    return Preset.objects.create(company=company, **defaults)


def make_client(username, company, **extra):
    user = make_client_user(username=username, **extra)
    ClientProfile.objects.create(user=user, company=company)
    return user


ROUTES_WITHOUT_PK = [
    ("client_home", {}),
    ("client_request_list", {}),
    ("client_preset_choice", {}),
]
ROUTES_WITH_PRESET_PK = [("client_request_create", "preset_pk")]
ROUTES_WITH_PK = [("client_request_detail", "pk"), ("client_request_fix", "pk")]


class ClientRouteAccessTests(TestCase):
    """Todas as rotas do cliente exigem papel CLIENT e ClientProfile."""

    def setUp(self):
        self.company = make_company()

    def _all_urls(self):
        urls = [reverse(name, kwargs=kwargs) for name, kwargs in ROUTES_WITHOUT_PK]
        urls += [reverse(name, kwargs={key: 1}) for name, key in ROUTES_WITH_PRESET_PK]
        urls += [reverse(name, kwargs={key: 1}) for name, key in ROUTES_WITH_PK]
        return urls

    def test_anonymous_is_redirected_to_login(self):
        for url in self._all_urls():
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("login"), response.url)

    def test_accountant_gets_403(self):
        self.client.force_login(make_accountant())
        for url in self._all_urls():
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 403)

    def test_client_without_profile_gets_controlled_page(self):
        orphan = make_client_user(username="sem.vinculo.solicitacoes")
        self.client.force_login(orphan)
        for url in self._all_urls():
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, "accounts/no_company.html")


class PresetChoiceIsolationTests(TestCase):
    def setUp(self):
        self.company = make_company("Empresa A")
        self.other_company = make_company("Empresa B")
        self.preset = make_preset(self.company, name="Preset ativo A")
        self.inactive_preset = make_preset(
            self.company, name="Preset inativo A", active=False
        )
        self.other_preset = make_preset(self.other_company, name="Preset ativo B")
        self.user = make_client("cliente.a", self.company)

    def test_choice_lists_only_active_presets_of_own_company(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("client_preset_choice"))
        presets = list(response.context["presets"])
        self.assertEqual(presets, [self.preset])

    def test_inactive_preset_is_not_reachable_by_direct_url(self):
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("client_request_create", kwargs={"preset_pk": self.inactive_preset.pk})
        )
        self.assertEqual(response.status_code, 404)

    def test_other_company_preset_is_not_reachable_by_direct_url(self):
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("client_request_create", kwargs={"preset_pk": self.other_preset.pk})
        )
        self.assertEqual(response.status_code, 404)

    def test_empty_state_when_company_inactive(self):
        self.other_company.active = False
        self.other_company.save(update_fields=["active"])
        other_user = make_client("cliente.b", self.other_company)
        self.client.force_login(other_user)
        response = self.client.get(reverse("client_preset_choice"))
        self.assertEqual(list(response.context["presets"]), [])


class RequestCreationTests(TestCase):
    def setUp(self):
        self.company = make_company()
        self.preset = make_preset(self.company, allow_edit_valor=True, allow_edit_complemento=False)
        self.locked_preset = make_preset(
            self.company,
            name="Preset valor fixo",
            allow_edit_valor=False,
            allow_edit_complemento=True,
            default_valor=Decimal("150.00"),
        )
        self.user = make_client("cliente.criacao", self.company)
        self.client.force_login(self.user)

    def _create_url(self, preset=None):
        preset = preset or self.preset
        return reverse("client_request_create", kwargs={"preset_pk": preset.pk})

    def test_valid_submission_creates_and_submits(self):
        response = self.client.post(
            self._create_url(),
            {
                "tomador": "Tomador Exemplo",
                "competencia": "2026-07-01",
                "valor": "100.10",
            },
        )
        emission_request = EmissionRequest.objects.get()
        self.assertRedirects(
            response,
            reverse("client_request_detail", kwargs={"pk": emission_request.pk}),
        )
        self.assertEqual(emission_request.status, Status.AGUARDANDO_REVISAO)
        self.assertEqual(emission_request.valor, Decimal("100.10"))
        self.assertEqual(emission_request.company, self.company)
        self.assertEqual(emission_request.preset_name, self.preset.name)
        self.assertEqual(
            emission_request.service_description, self.preset.service_description
        )
        self.assertTrue(emission_request.allow_edit_valor_snapshot)
        self.assertFalse(emission_request.allow_edit_complemento_snapshot)
        events = list(ReviewEvent.objects.filter(request=emission_request))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].action, Action.SUBMITTED)
        self.assertEqual(events[0].actor, self.user)

    def test_locked_valor_ignores_posted_value_and_uses_preset_default(self):
        response = self.client.post(
            self._create_url(self.locked_preset),
            {
                "tomador": "Tomador Exemplo",
                "competencia": "2026-07-01",
                "valor": "999999.99",  # não deveria existir no form; ignorado
                "complemento": "Complemento informado",
            },
        )
        emission_request = EmissionRequest.objects.get()
        self.assertRedirects(
            response,
            reverse("client_request_detail", kwargs={"pk": emission_request.pk}),
        )
        self.assertEqual(emission_request.valor, Decimal("150.00"))
        self.assertEqual(emission_request.complemento, "Complemento informado")

    def test_locked_complemento_ignores_posted_value(self):
        response = self.client.post(
            self._create_url(),
            {
                "tomador": "Tomador Exemplo",
                "competencia": "2026-07-01",
                "valor": "50.00",
                "complemento": "Não deveria ser salvo",
            },
        )
        emission_request = EmissionRequest.objects.get()
        self.assertRedirects(
            response,
            reverse("client_request_detail", kwargs={"pk": emission_request.pk}),
        )
        self.assertEqual(emission_request.complemento, "")

    def test_tomador_and_competencia_are_required(self):
        response = self.client.post(
            self._create_url(), {"valor": "50.00"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(EmissionRequest.objects.exists())
        self.assertTrue(response.context["form"].errors)

    def test_zero_valor_is_rejected(self):
        response = self.client.post(
            self._create_url(),
            {"tomador": "Tomador", "competencia": "2026-07-01", "valor": "0"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(EmissionRequest.objects.exists())

    def test_zero_valor_error_is_announced_as_accessible_alert(self):
        response = self.client.post(
            self._create_url(),
            {"tomador": "Tomador", "competencia": "2026-07-01", "valor": "0"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors.get("valor"))
        self.assertContains(response, 'role="alert"')
        self.assertFalse(EmissionRequest.objects.exists())
        self.assertFalse(ReviewEvent.objects.exists())

    def test_negative_valor_is_rejected(self):
        response = self.client.post(
            self._create_url(),
            {"tomador": "Tomador", "competencia": "2026-07-01", "valor": "-1"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(EmissionRequest.objects.exists())

    def test_preset_deactivated_between_get_and_post_returns_404_and_creates_nothing(self):
        get_response = self.client.get(self._create_url())
        self.assertEqual(get_response.status_code, 200)

        self.preset.active = False
        self.preset.save(update_fields=["active"])

        post_response = self.client.post(
            self._create_url(),
            {"tomador": "Tomador", "competencia": "2026-07-01", "valor": "10.00"},
        )
        self.assertEqual(post_response.status_code, 404)
        self.assertFalse(EmissionRequest.objects.exists())

    def test_status_posted_is_ignored(self):
        response = self.client.post(
            self._create_url(),
            {
                "tomador": "Tomador",
                "competencia": "2026-07-01",
                "valor": "10.00",
                "status": Status.APROVADA,
            },
        )
        emission_request = EmissionRequest.objects.get()
        self.assertRedirects(
            response,
            reverse("client_request_detail", kwargs={"pk": emission_request.pk}),
        )
        self.assertEqual(emission_request.status, Status.AGUARDANDO_REVISAO)

    def test_company_and_preset_posted_are_ignored(self):
        other_company = make_company("Outra Empresa Forjada")
        other_preset = make_preset(other_company, name="Preset forjado")
        response = self.client.post(
            self._create_url(),
            {
                "tomador": "Tomador",
                "competencia": "2026-07-01",
                "valor": "10.00",
                "company": other_company.pk,
                "preset": other_preset.pk,
            },
        )
        emission_request = EmissionRequest.objects.get()
        self.assertRedirects(
            response,
            reverse("client_request_detail", kwargs={"pk": emission_request.pk}),
        )
        self.assertEqual(emission_request.company, self.company)
        self.assertEqual(emission_request.preset, self.preset)

    def test_actor_posted_is_ignored(self):
        other_user = make_client("cliente.forjado", self.company)
        response = self.client.post(
            self._create_url(),
            {
                "tomador": "Tomador",
                "competencia": "2026-07-01",
                "valor": "10.00",
                "created_by": other_user.pk,
                "actor": other_user.pk,
            },
        )
        emission_request = EmissionRequest.objects.get()
        self.assertRedirects(
            response,
            reverse("client_request_detail", kwargs={"pk": emission_request.pk}),
        )
        self.assertEqual(emission_request.created_by, self.user)
        event = ReviewEvent.objects.get(request=emission_request)
        self.assertEqual(event.actor, self.user)


class RequestListAndDetailIsolationTests(TestCase):
    def setUp(self):
        self.company = make_company("Empresa A")
        self.other_company = make_company("Empresa B")
        self.preset = make_preset(self.company)
        self.other_preset = make_preset(self.other_company)
        self.user = make_client("cliente.lista", self.company)
        self.other_user = make_client("cliente.outra", self.other_company)

        self.own_request = services.create_and_submit(
            self.preset,
            self.user,
            tomador="Tomador próprio",
            competencia="2026-07-01",
            valor="10.00",
        )
        self.other_request = services.create_and_submit(
            self.other_preset,
            self.other_user,
            tomador="Tomador alheio",
            competencia="2026-07-01",
            valor="20.00",
        )

    def test_list_shows_only_own_company_requests(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("client_request_list"))
        results = list(response.context["requests"])
        self.assertEqual(results, [self.own_request])

    def test_detail_of_other_company_request_is_404(self):
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("client_request_detail", kwargs={"pk": self.other_request.pk})
        )
        self.assertEqual(response.status_code, 404)

    def test_fix_of_other_company_request_is_404(self):
        services.return_for_fix(self.other_request, self.other_user, "Motivo.")
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("client_request_fix", kwargs={"pk": self.other_request.pk})
        )
        self.assertEqual(response.status_code, 404)

    def test_pagination_does_not_mix_companies(self):
        for index in range(12):
            services.create_and_submit(
                self.preset,
                self.user,
                tomador=f"Tomador {index}",
                competencia="2026-07-01",
                valor="10.00",
            )
        self.client.force_login(self.user)
        response = self.client.get(reverse("client_request_list"))
        page_results = list(response.context["requests"])
        self.assertEqual(len(page_results), 10)
        for emission_request in page_results:
            self.assertEqual(emission_request.company, self.company)

    def test_detail_shows_fiscal_disclaimer(self):
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("client_request_detail", kwargs={"pk": self.own_request.pk})
        )
        self.assertContains(response, "DOCUMENTO SEM VALOR FISCAL")

    def test_review_note_hidden_when_empty(self):
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("client_request_detail", kwargs={"pk": self.own_request.pk})
        )
        self.assertNotContains(response, "Motivo da devolução")

    def test_review_note_shown_when_present(self):
        services.return_for_fix(self.own_request, self.user, "Falta detalhar.")
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("client_request_detail", kwargs={"pk": self.own_request.pk})
        )
        self.assertContains(response, "Falta detalhar.")


class SnapshotStabilityTests(TestCase):
    def setUp(self):
        self.company = make_company("Empresa Original")
        self.other_company = make_company("Empresa Destino")
        self.preset = make_preset(
            self.company,
            name="Nome original",
            service_description="Descrição original",
            allow_edit_valor=True,
            allow_edit_complemento=False,
        )
        self.user = make_client("cliente.snapshot", self.company)
        self.emission_request = services.create_and_submit(
            self.preset,
            self.user,
            tomador="Tomador",
            competencia="2026-07-01",
            valor="10.00",
        )

    def test_editing_preset_does_not_change_old_request_snapshot(self):
        self.preset.name = "Nome alterado depois"
        self.preset.service_description = "Descrição alterada depois"
        self.preset.allow_edit_valor = False
        self.preset.allow_edit_complemento = True
        self.preset.save()

        self.emission_request.refresh_from_db()
        self.assertEqual(self.emission_request.preset_name, "Nome original")
        self.assertEqual(
            self.emission_request.service_description, "Descrição original"
        )
        self.assertTrue(self.emission_request.allow_edit_valor_snapshot)
        self.assertFalse(self.emission_request.allow_edit_complemento_snapshot)

    def test_moving_preset_company_does_not_move_old_request(self):
        self.preset.company = self.other_company
        self.preset.save(update_fields=["company"])

        self.emission_request.refresh_from_db()
        self.assertEqual(self.emission_request.company, self.company)

        self.client.force_login(self.user)
        response = self.client.get(
            reverse("client_request_detail", kwargs={"pk": self.emission_request.pk})
        )
        self.assertEqual(response.status_code, 200)


class RequestStateTests(TestCase):
    def setUp(self):
        self.company = make_company()
        self.preset = make_preset(self.company)
        self.user = make_client("cliente.estado", self.company)
        self.accountant = make_accountant()
        self.emission_request = services.create_and_submit(
            self.preset,
            self.user,
            tomador="Tomador",
            competencia="2026-07-01",
            valor="10.00",
        )
        self.client.force_login(self.user)

    def _fix_url(self):
        return reverse("client_request_fix", kwargs={"pk": self.emission_request.pk})

    def test_aguardando_revisao_cannot_be_fixed(self):
        get_response = self.client.get(self._fix_url())
        self.assertEqual(get_response.status_code, 404)

        post_response = self.client.post(
            self._fix_url(),
            {"tomador": "Adulterado", "competencia": "2026-08-01", "valor": "1.00"},
        )
        self.assertEqual(post_response.status_code, 404)
        self.emission_request.refresh_from_db()
        self.assertEqual(self.emission_request.tomador, "Tomador")
        self.assertEqual(
            ReviewEvent.objects.filter(request=self.emission_request).count(), 1
        )

    def test_aprovada_cannot_be_fixed(self):
        services.approve(self.emission_request, self.accountant)
        response = self.client.get(self._fix_url())
        self.assertEqual(response.status_code, 404)

    def test_devolvida_can_be_fixed_and_resubmit_clears_review_note(self):
        services.return_for_fix(
            self.emission_request, self.accountant, "Falta detalhar o serviço."
        )
        get_response = self.client.get(self._fix_url())
        self.assertEqual(get_response.status_code, 200)

        response = self.client.post(
            self._fix_url(),
            {
                "tomador": "Tomador corrigido",
                "competencia": "2026-08-01",
                "valor": "20.00",
            },
        )
        self.assertRedirects(
            response,
            reverse(
                "client_request_detail", kwargs={"pk": self.emission_request.pk}
            ),
        )
        self.emission_request.refresh_from_db()
        self.assertEqual(self.emission_request.status, Status.AGUARDANDO_REVISAO)
        self.assertEqual(self.emission_request.tomador, "Tomador corrigido")
        self.assertEqual(self.emission_request.review_note, "")

        returned_event = ReviewEvent.objects.get(
            request=self.emission_request, action=Action.RETURNED
        )
        self.assertEqual(returned_event.note, "Falta detalhar o serviço.")
        submitted_events = ReviewEvent.objects.filter(
            request=self.emission_request, action=Action.SUBMITTED
        )
        self.assertEqual(submitted_events.count(), 2)

    def test_fix_uses_snapshot_flags_not_current_preset_flags(self):
        services.return_for_fix(self.emission_request, self.accountant, "Motivo.")
        # Preset muda depois de a solicitação existir: a correção não deve
        # seguir essa mudança.
        self.preset.allow_edit_valor = False
        self.preset.allow_edit_complemento = True
        self.preset.save()

        response = self.client.get(self._fix_url())
        form = response.context["form"]
        self.assertIn("valor", form.fields)
        self.assertNotIn("complemento", form.fields)

    def test_invalid_transition_leaves_no_partial_event(self):
        services.approve(self.emission_request, self.accountant)
        events_before = ReviewEvent.objects.filter(
            request=self.emission_request
        ).count()

        with self.assertRaises(Exception):
            services.update_and_resubmit(
                self.emission_request,
                self.user,
                tomador="Não deveria salvar",
                competencia="2026-09-01",
                valor="1.00",
            )
        self.emission_request.refresh_from_db()
        self.assertEqual(self.emission_request.status, Status.APROVADA)
        self.assertEqual(
            ReviewEvent.objects.filter(request=self.emission_request).count(),
            events_before,
        )


class InactiveCompanyClientTests(TestCase):
    def setUp(self):
        self.company = make_company(active=False)
        self.preset = make_preset(self.company)
        self.user = make_client("cliente.inativa", self.company)
        self.accountant = make_accountant()
        # Solicitação histórica criada antes da empresa ficar inativa.
        self.company.active = True
        self.company.save(update_fields=["active"])
        self.emission_request = services.create_and_submit(
            self.preset,
            self.user,
            tomador="Tomador",
            competencia="2026-07-01",
            valor="10.00",
        )
        services.return_for_fix(self.emission_request, self.accountant, "Motivo.")
        self.company.active = False
        self.company.save(update_fields=["active"])
        self.client.force_login(self.user)

    def test_list_and_detail_remain_visible(self):
        list_response = self.client.get(reverse("client_request_list"))
        self.assertEqual(list_response.status_code, 200)
        self.assertIn(self.emission_request, list(list_response.context["requests"]))

        detail_response = self.client.get(
            reverse("client_request_detail", kwargs={"pk": self.emission_request.pk})
        )
        self.assertEqual(detail_response.status_code, 200)

    def test_creation_is_blocked(self):
        choice_response = self.client.get(reverse("client_preset_choice"))
        self.assertEqual(list(choice_response.context["presets"]), [])

        create_response = self.client.get(
            reverse("client_request_create", kwargs={"preset_pk": self.preset.pk})
        )
        self.assertEqual(create_response.status_code, 404)

    def test_fix_is_blocked(self):
        response = self.client.get(
            reverse("client_request_fix", kwargs={"pk": self.emission_request.pk})
        )
        self.assertEqual(response.status_code, 404)

        post_response = self.client.post(
            reverse("client_request_fix", kwargs={"pk": self.emission_request.pk}),
            {"tomador": "Adulterado", "competencia": "2026-08-01", "valor": "1.00"},
        )
        self.assertEqual(post_response.status_code, 404)


class CsrfRealProtectionTests(TestCase):
    """Comprova a proteção CSRF real nos dois endpoints mutáveis do cliente."""

    def setUp(self):
        self.company = make_company()
        self.preset = make_preset(self.company)
        self.user = make_client_user(username="cliente.csrf")
        ClientProfile.objects.create(user=self.user, company=self.company)
        self.accountant = make_accountant()
        self.csrf_client = Client(enforce_csrf_checks=True)

    def _get_csrf_token(self, url):
        response = self.csrf_client.get(url)
        return response.cookies["csrftoken"].value

    def test_create_without_token_is_forbidden(self):
        self.csrf_client.force_login(self.user)
        url = reverse("client_request_create", kwargs={"preset_pk": self.preset.pk})
        response = self.csrf_client.post(
            url,
            {"tomador": "Tomador", "competencia": "2026-07-01", "valor": "10.00"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(EmissionRequest.objects.exists())

    def test_create_with_valid_token_succeeds(self):
        self.csrf_client.force_login(self.user)
        url = reverse("client_request_create", kwargs={"preset_pk": self.preset.pk})
        token = self._get_csrf_token(url)
        response = self.csrf_client.post(
            url,
            {
                "tomador": "Tomador",
                "competencia": "2026-07-01",
                "valor": "10.00",
                "csrfmiddlewaretoken": token,
            },
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(EmissionRequest.objects.count(), 1)

    def test_fix_without_token_is_forbidden(self):
        emission_request = services.create_and_submit(
            self.preset,
            self.user,
            tomador="Tomador",
            competencia="2026-07-01",
            valor="10.00",
        )
        services.return_for_fix(emission_request, self.accountant, "Motivo.")
        self.csrf_client.force_login(self.user)
        url = reverse("client_request_fix", kwargs={"pk": emission_request.pk})
        response = self.csrf_client.post(
            url,
            {"tomador": "Adulterado", "competencia": "2026-08-01", "valor": "1.00"},
        )
        self.assertEqual(response.status_code, 403)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.tomador, "Tomador")
        self.assertEqual(
            ReviewEvent.objects.filter(request=emission_request).count(), 2
        )

    def test_fix_with_valid_token_succeeds(self):
        emission_request = services.create_and_submit(
            self.preset,
            self.user,
            tomador="Tomador",
            competencia="2026-07-01",
            valor="10.00",
        )
        services.return_for_fix(emission_request, self.accountant, "Motivo.")
        self.csrf_client.force_login(self.user)
        url = reverse("client_request_fix", kwargs={"pk": emission_request.pk})
        token = self._get_csrf_token(url)
        response = self.csrf_client.post(
            url,
            {
                "tomador": "Tomador corrigido",
                "competencia": "2026-08-01",
                "valor": "20.00",
                "csrfmiddlewaretoken": token,
            },
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 302)
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.tomador, "Tomador corrigido")
        self.assertEqual(emission_request.status, Status.AGUARDANDO_REVISAO)


class ViewControlledErrorTests(TestCase):
    """A view responde de forma controlada quando o serviço rejeita (sem 500)."""

    def setUp(self):
        self.company = make_company()
        self.preset = make_preset(self.company)
        self.user = make_client("cliente.excecao", self.company)
        self.client.force_login(self.user)

    def test_create_view_handles_inactive_preset_exception_without_500(self):
        from unittest import mock

        from apps.service_requests.domain import InactivePreset

        with mock.patch(
            "apps.service_requests.views_client.services.create_and_submit",
            side_effect=InactivePreset("preset inativo"),
        ):
            response = self.client.post(
                reverse(
                    "client_request_create", kwargs={"preset_pk": self.preset.pk}
                ),
                {
                    "tomador": "Tomador",
                    "competencia": "2026-07-01",
                    "valor": "10.00",
                },
            )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(EmissionRequest.objects.exists())

    def test_fix_view_handles_invalid_transition_exception_without_500(self):
        from unittest import mock

        from apps.service_requests.domain import InvalidTransition

        emission_request = services.create_and_submit(
            self.preset,
            self.user,
            tomador="Tomador",
            competencia="2026-07-01",
            valor="10.00",
        )
        services.return_for_fix(emission_request, make_accountant(), "Motivo.")

        with mock.patch(
            "apps.service_requests.views_client.services.update_and_resubmit",
            side_effect=InvalidTransition("já mudou de estado"),
        ):
            response = self.client.post(
                reverse("client_request_fix", kwargs={"pk": emission_request.pk}),
                {
                    "tomador": "Tomador corrigido",
                    "competencia": "2026-08-01",
                    "valor": "20.00",
                },
            )
        self.assertEqual(response.status_code, 302)
