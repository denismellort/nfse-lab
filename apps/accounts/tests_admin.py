"""Testes do AdminSite restrito, coerência role↔is_staff e formulários do Admin."""
from django.contrib import admin
from django.test import TestCase
from django.urls import reverse

from apps.accounts.forms import PortalUserCreationForm
from apps.accounts.models import User
from apps.companies.forms import ClientProfileAdminForm
from apps.companies.models import ClientProfile, Company
from apps.presets.models import Preset
from apps.service_requests.models import EmissionRequest, ReviewEvent
from portal.admin import AccountantAdminSite


class AdminSiteIntegrationTests(TestCase):
    def test_default_site_is_accountant_admin_site(self):
        self.assertEqual(admin.site.__class__.__name__, "AccountantAdminSite")
        self.assertIsInstance(admin.site._wrapped, AccountantAdminSite)

    def test_expected_models_remain_registered(self):
        for model in (
            User,
            Company,
            ClientProfile,
            Preset,
            EmissionRequest,
            ReviewEvent,
        ):
            self.assertIn(model, admin.site._registry)


class AdminAccessTests(TestCase):
    def setUp(self):
        self.accountant = User.objects.create_user(
            username="contador",
            email="contador@example.invalid",
            password="senha-segura-123",
            role=User.Role.ACCOUNTANT,
            is_staff=True,
        )
        self.client_user = User.objects.create_user(
            username="cliente",
            email="cliente@example.invalid",
            password="senha-segura-123",
            role=User.Role.CLIENT,
        )
        self.company = Company.objects.create(
            name="Empresa Secreta", cnpj="00.000.000/0000-00"
        )

    def _assert_no_admin_access(self, response):
        # Sem acesso, sem loop (um único redirect ao login do Admin) e sem 500.
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response.url)

    def test_accountant_accesses_admin(self):
        self.client.force_login(self.accountant)
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 200)

    def test_client_does_not_access_admin(self):
        self.client.force_login(self.client_user)
        response = self.client.get(reverse("admin:index"))
        self._assert_no_admin_access(response)
        # Não vê dados do Admin (nem lista de empresas).
        follow = self.client.get(reverse("admin:index"), follow=True)
        self.assertNotEqual(follow.status_code, 500)
        self.assertNotContains(follow, "Empresa Secreta")

    def test_client_with_accidental_is_staff_still_blocked(self):
        # Estado incoerente forçado direto no ORM (contornando o form).
        self.client_user.is_staff = True
        self.client_user.save(update_fields=["is_staff"])
        self.client.force_login(self.client_user)
        response = self.client.get(reverse("admin:index"))
        self._assert_no_admin_access(response)


class RoleStaffCoherenceFormTests(TestCase):
    base = {
        "username": "novo.usuario",
        "password1": "senha-forte-987",
        "password2": "senha-forte-987",
    }

    def _form(self, **overrides):
        return PortalUserCreationForm(data={**self.base, **overrides})

    def test_client_with_is_staff_is_invalid(self):
        form = self._form(role=User.Role.CLIENT, is_staff=True)
        self.assertFalse(form.is_valid())

    def test_accountant_without_is_staff_is_invalid(self):
        form = self._form(role=User.Role.ACCOUNTANT, is_staff=False)
        self.assertFalse(form.is_valid())

    def test_client_without_is_staff_is_valid(self):
        form = self._form(role=User.Role.CLIENT, is_staff=False)
        self.assertTrue(form.is_valid(), form.errors)

    def test_accountant_with_is_staff_is_valid(self):
        form = self._form(role=User.Role.ACCOUNTANT, is_staff=True)
        self.assertTrue(form.is_valid(), form.errors)


class ClientProfileAdminFormTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(
            name="Empresa Exemplo", cnpj="00.000.000/0000-00"
        )
        self.client_user = User.objects.create_user(
            username="cliente",
            email="cliente@example.invalid",
            password="senha-segura-123",
            role=User.Role.CLIENT,
        )
        self.accountant = User.objects.create_user(
            username="contador",
            email="contador@example.invalid",
            password="senha-segura-123",
            role=User.Role.ACCOUNTANT,
            is_staff=True,
        )

    def test_user_queryset_excludes_accountants(self):
        form = ClientProfileAdminForm()
        users = list(form.fields["user"].queryset)
        self.assertIn(self.client_user, users)
        self.assertNotIn(self.accountant, users)

    def test_accepts_client_user(self):
        form = ClientProfileAdminForm(
            data={"user": self.client_user.pk, "company": self.company.pk}
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_rejects_accountant_user(self):
        form = ClientProfileAdminForm(
            data={"user": self.accountant.pk, "company": self.company.pk}
        )
        self.assertFalse(form.is_valid())


class Etapa1ProtectionsPreservedTests(TestCase):
    def test_emission_request_status_is_readonly_in_admin(self):
        model_admin = admin.site._registry[EmissionRequest]
        self.assertIn("status", model_admin.readonly_fields)

    def test_review_event_admin_forbids_write_operations(self):
        model_admin = admin.site._registry[ReviewEvent]
        self.assertFalse(model_admin.has_add_permission(request=None))
        self.assertFalse(model_admin.has_change_permission(request=None))
        self.assertFalse(model_admin.has_delete_permission(request=None))
