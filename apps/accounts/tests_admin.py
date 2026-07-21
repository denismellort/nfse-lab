"""Testes do AdminSite restrito (superuser-only), coerência role/is_staff/
is_superuser e formulários do Admin."""
from django.contrib import admin
from django.test import TestCase
from django.urls import reverse

from apps.accounts.forms import PortalUserChangeForm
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
        # Backoffice real = superusuário ACCOUNTANT (política superuser-only).
        self.superuser_accountant = User.objects.create_superuser(
            username="contador",
            email="contador@example.invalid",
            password="senha-segura-123",
        )
        # ACCOUNTANT com is_staff mas sem is_superuser: sem backoffice.
        self.plain_accountant = User.objects.create_user(
            username="contador.simples",
            email="contador.simples@example.invalid",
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

    def test_superuser_accountant_administers_for_real(self):
        # Prova de administração real (não apenas HTTP 200 no índice):
        # cada changelist relevante carrega e mostra dados.
        self.client.force_login(self.superuser_accountant)
        index = self.client.get(reverse("admin:index"))
        self.assertEqual(index.status_code, 200)
        self.assertContains(index, "Empresas")

        companies = self.client.get(reverse("admin:companies_company_changelist"))
        self.assertEqual(companies.status_code, 200)
        self.assertContains(companies, "Empresa Secreta")

        for view_name in (
            "admin:companies_clientprofile_changelist",
            "admin:presets_preset_changelist",
            "admin:accounts_user_changelist",
        ):
            response = self.client.get(reverse(view_name))
            self.assertEqual(response.status_code, 200)

    def test_plain_accountant_is_blocked(self):
        # ACCOUNTANT com is_staff mas sem is_superuser: sem backoffice (2.1).
        self.client.force_login(self.plain_accountant)
        response = self.client.get(reverse("admin:index"))
        self._assert_no_admin_access(response)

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


class UserCreationViaAdminTests(TestCase):
    """POST na rota real de criação (admin:accounts_user_add)."""

    def setUp(self):
        self.superuser = User.objects.create_superuser(
            username="contador",
            email="contador@example.invalid",
            password="senha-segura-123",
        )
        self.client.force_login(self.superuser)

    def _post_add(self, **extra):
        data = {
            "username": "novo.usuario",
            "password1": "senha-forte-987!!",
            "password2": "senha-forte-987!!",
            **extra,
        }
        return self.client.post(reverse("admin:accounts_user_add"), data)

    def test_normal_creation_yields_plain_client(self):
        response = self._post_add()
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="novo.usuario")
        self.assertEqual(user.role, User.Role.CLIENT)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_tampered_post_is_still_forced_to_safe_client(self):
        # O formulário não expõe estes campos, mas um POST adulterado não deve
        # conseguir elevar privilégios: save() força os valores seguros.
        response = self._post_add(
            role=User.Role.ACCOUNTANT, is_staff="on", is_superuser="on"
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="novo.usuario")
        self.assertEqual(user.role, User.Role.CLIENT)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)


class PortalUserChangeFormCoherenceTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(
            name="Empresa Exemplo", cnpj="00.000.000/0000-00"
        )

    def _form(self, instance, **overrides):
        # Parte dos dados iniciais reais do form (inclui campos obrigatórios
        # como date_joined) e sobrepõe apenas o que o teste quer variar.
        unbound = PortalUserChangeForm(instance=instance)
        data = {
            name: unbound.get_initial_for_field(field, name)
            for name, field in unbound.fields.items()
        }
        data.update(
            username=instance.username,
            role=instance.role,
            is_staff=instance.is_staff,
            is_superuser=instance.is_superuser,
        )
        data.update(overrides)
        return PortalUserChangeForm(data=data, instance=instance)

    def test_client_with_is_staff_is_invalid(self):
        user = User.objects.create_user(
            username="cliente1", password="x", role=User.Role.CLIENT
        )
        form = self._form(user, role=User.Role.CLIENT, is_staff=True)
        self.assertFalse(form.is_valid())

    def test_client_with_is_superuser_is_invalid(self):
        user = User.objects.create_user(
            username="cliente2", password="x", role=User.Role.CLIENT
        )
        form = self._form(user, role=User.Role.CLIENT, is_superuser=True)
        self.assertFalse(form.is_valid())

    def test_accountant_without_is_staff_is_invalid(self):
        user = User.objects.create_user(
            username="contador1", password="x", role=User.Role.ACCOUNTANT,
            is_staff=True, is_superuser=True,
        )
        form = self._form(
            user, role=User.Role.ACCOUNTANT, is_staff=False, is_superuser=True
        )
        self.assertFalse(form.is_valid())

    def test_accountant_without_is_superuser_is_invalid(self):
        user = User.objects.create_user(
            username="contador2", password="x", role=User.Role.ACCOUNTANT,
            is_staff=True, is_superuser=True,
        )
        form = self._form(
            user, role=User.Role.ACCOUNTANT, is_staff=True, is_superuser=False
        )
        self.assertFalse(form.is_valid())

    def test_valid_client_state_is_accepted(self):
        user = User.objects.create_user(
            username="cliente3", password="x", role=User.Role.CLIENT
        )
        form = self._form(user, role=User.Role.CLIENT, is_staff=False, is_superuser=False)
        self.assertTrue(form.is_valid(), form.errors)

    def test_valid_accountant_state_is_accepted(self):
        user = User.objects.create_user(
            username="contador3", password="x", role=User.Role.ACCOUNTANT,
            is_staff=True, is_superuser=True,
        )
        form = self._form(
            user, role=User.Role.ACCOUNTANT, is_staff=True, is_superuser=True
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_promoting_linked_client_to_accountant_is_rejected(self):
        user = User.objects.create_user(
            username="cliente.vinculado", password="x", role=User.Role.CLIENT
        )
        ClientProfile.objects.create(user=user, company=self.company)
        form = self._form(
            user, role=User.Role.ACCOUNTANT, is_staff=True, is_superuser=True
        )
        self.assertFalse(form.is_valid())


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
