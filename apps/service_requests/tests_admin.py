"""Endurecimento do Admin: EmissionRequestAdmin somente inspeção e
Preset.company somente leitura após a criação."""
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.companies.models import Company
from apps.presets.models import Preset
from apps.service_requests import services
from apps.service_requests.models import ReviewEvent


def make_superuser_accountant(username="contador.admin"):
    return User.objects.create_superuser(
        username=username,
        email=f"{username}@example.invalid",
        password="senha-segura-123",
    )


class EmissionRequestAdminReadOnlyTests(TestCase):
    def setUp(self):
        self.superuser = make_superuser_accountant()
        self.company = Company.objects.create(name="Empresa Admin", cnpj="")
        self.preset = Preset.objects.create(
            company=self.company,
            name="Preset admin",
            service_description="Descrição fictícia",
            allow_edit_valor=True,
        )
        self.client_user = User.objects.create_user(
            username="cliente.admin",
            email="cliente.admin@example.invalid",
            password="senha-segura-123",
            role=User.Role.CLIENT,
        )
        self.emission_request = services.create_and_submit(
            self.preset,
            self.client_user,
            tomador="Tomador",
            competencia="2026-07-01",
            valor="10.00",
        )
        self.client.force_login(self.superuser)

    def _change_url(self):
        return reverse(
            "admin:service_requests_emissionrequest_change",
            args=[self.emission_request.pk],
        )

    def test_superuser_can_open_detail_for_inspection(self):
        response = self.client.get(self._change_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tomador")

    def test_add_permission_is_denied(self):
        response = self.client.get(
            reverse("admin:service_requests_emissionrequest_add")
        )
        self.assertEqual(response.status_code, 403)

    def test_delete_permission_is_denied(self):
        response = self.client.post(
            reverse(
                "admin:service_requests_emissionrequest_delete",
                args=[self.emission_request.pk],
            )
        )
        self.assertEqual(response.status_code, 403)

    def test_post_to_change_view_does_not_alter_fields_or_updated_at(self):
        original_updated_at = self.emission_request.updated_at
        response = self.client.post(
            self._change_url(),
            {
                "tomador": "Adulterado via admin",
                "valor": "999.99",
                "status": "APROVADA",
            },
        )
        self.assertEqual(response.status_code, 403)
        self.emission_request.refresh_from_db()
        self.assertEqual(self.emission_request.tomador, "Tomador")
        self.assertEqual(self.emission_request.updated_at, original_updated_at)

    def test_no_admin_action_creates_review_event(self):
        events_before = ReviewEvent.objects.filter(
            request=self.emission_request
        ).count()
        self.client.post(
            self._change_url(), {"tomador": "Adulterado", "status": "APROVADA"}
        )
        self.assertEqual(
            ReviewEvent.objects.filter(request=self.emission_request).count(),
            events_before,
        )


class PresetAdminCompanyReadonlyTests(TestCase):
    def setUp(self):
        self.superuser = make_superuser_accountant("contador.preset")
        self.company = Company.objects.create(name="Empresa Preset", cnpj="")
        self.other_company = Company.objects.create(name="Outra Empresa", cnpj="")
        self.client.force_login(self.superuser)

    def test_company_is_editable_on_add_form(self):
        model_admin = self._preset_admin()
        readonly = model_admin.get_readonly_fields(request=None, obj=None)
        self.assertNotIn("company", readonly)

    def test_company_is_readonly_on_change_form(self):
        preset = Preset.objects.create(
            company=self.company,
            name="Preset existente",
            service_description="Descrição fictícia",
            allow_edit_valor=True,
        )
        model_admin = self._preset_admin()
        readonly = model_admin.get_readonly_fields(request=None, obj=preset)
        self.assertIn("company", readonly)

    def test_tampered_post_cannot_move_preset_between_companies(self):
        preset = Preset.objects.create(
            company=self.company,
            name="Preset existente",
            service_description="Descrição fictícia",
            allow_edit_valor=True,
        )
        response = self.client.post(
            reverse("admin:presets_preset_change", args=[preset.pk]),
            {
                "company": self.other_company.pk,
                "name": preset.name,
                "service_description": preset.service_description,
                "allow_edit_valor": "on",
            },
        )
        self.assertNotEqual(response.status_code, 500)
        preset.refresh_from_db()
        self.assertEqual(preset.company, self.company)

    @staticmethod
    def _preset_admin():
        from django.contrib import admin

        return admin.site._registry[Preset]
