"""Formatação monetária pt-BR compartilhada (filtro ``brl``).

``BrlFilterTests`` cobre o filtro isoladamente (sem banco); as demais classes
confirmam que as telas do cliente e do contador usam o formatter.
"""
from decimal import Decimal

from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from apps.accounts.tests_auth import make_accountant
from apps.service_requests import services
from apps.service_requests.templatetags.service_request_extras import brl
from apps.service_requests.tests_client_views import make_client, make_company, make_preset


class BrlFilterTests(SimpleTestCase):
    def test_formats_typical_value(self):
        self.assertEqual(brl(Decimal("100.10")), "R$ 100,10")

    def test_formats_value_with_thousands_separator(self):
        self.assertEqual(brl(Decimal("1234.56")), "R$ 1.234,56")

    def test_formats_small_value_with_leading_zero_cents(self):
        self.assertEqual(brl(Decimal("0.01")), "R$ 0,01")

    def test_formats_large_value_with_multiple_thousand_groups(self):
        self.assertEqual(brl(Decimal("1234567.89")), "R$ 1.234.567,89")

    def test_preserves_decimal_precision_no_float_rounding(self):
        # 100.10 não é representável exatamente em float; o filtro nunca
        # deve passar por float para chegar a este resultado.
        self.assertEqual(brl(Decimal("100.10")), "R$ 100,10")

    def test_accepts_numeric_string(self):
        self.assertEqual(brl("50.00"), "R$ 50,00")

    def test_missing_value_is_controlled(self):
        self.assertEqual(brl(None), "—")
        self.assertEqual(brl(""), "—")

    def test_non_numeric_value_is_controlled(self):
        self.assertEqual(brl("não é número"), "—")


class ClientTemplatesUseFormatterTests(TestCase):
    def setUp(self):
        self.company = make_company()
        self.preset = make_preset(
            self.company, allow_edit_valor=False, default_valor=Decimal("1234.56")
        )
        self.editable_preset = make_preset(
            self.company, name="Preset editável", allow_edit_valor=True
        )
        self.user = make_client("cliente.formatacao", self.company)
        self.client.force_login(self.user)

    def test_create_screen_shows_locked_value_formatted(self):
        response = self.client.get(
            reverse("client_request_create", kwargs={"preset_pk": self.preset.pk})
        )
        self.assertContains(response, "R$ 1.234,56")

    def test_preset_choice_screen_shows_locked_value_formatted(self):
        response = self.client.get(reverse("client_preset_choice"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "R$ 1.234,56")
        self.assertNotContains(response, "R$ 1234,56")

    def test_detail_screen_shows_value_formatted(self):
        emission_request = services.create_and_submit(
            self.editable_preset,
            self.user,
            tomador="Tomador",
            competencia="2026-07-01",
            valor="100.10",
        )
        response = self.client.get(
            reverse("client_request_detail", kwargs={"pk": emission_request.pk})
        )
        self.assertContains(response, "R$ 100,10")

    def test_list_screen_shows_value_formatted(self):
        services.create_and_submit(
            self.editable_preset,
            self.user,
            tomador="Tomador",
            competencia="2026-07-01",
            valor="1234.56",
        )
        response = self.client.get(reverse("client_request_list"))
        self.assertContains(response, "R$ 1.234,56")


class AccountantTemplatesUseFormatterTests(TestCase):
    def setUp(self):
        self.company = make_company()
        self.preset = make_preset(self.company, allow_edit_valor=True)
        self.user = make_client("cliente.formatacao.contador", self.company)
        self.accountant = make_accountant()
        self.client.force_login(self.accountant)
        self.emission_request = services.create_and_submit(
            self.preset,
            self.user,
            tomador="Tomador",
            competencia="2026-07-01",
            valor="1234.56",
        )

    def test_queue_shows_value_formatted(self):
        response = self.client.get(reverse("review_queue"))
        self.assertContains(response, "R$ 1.234,56")

    def test_detail_shows_value_formatted(self):
        response = self.client.get(
            reverse("review_detail", kwargs={"pk": self.emission_request.pk})
        )
        self.assertContains(response, "R$ 1.234,56")
