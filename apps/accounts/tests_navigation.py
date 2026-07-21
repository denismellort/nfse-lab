"""Testes do context processor de navegação e do template 404 customizado."""
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.tests_auth import make_accountant, make_client_user, make_plain_accountant


class PortalNavigationContextProcessorTests(TestCase):
    def test_anonymous_has_no_navigation_flags(self):
        response = self.client.get(reverse("login"))
        self.assertFalse(response.context["nav_is_client"])
        self.assertFalse(response.context["nav_can_backoffice"])

    def test_client_has_client_flag_only(self):
        self.client.force_login(make_client_user())
        response = self.client.get(reverse("client_home"))
        self.assertTrue(response.context["nav_is_client"])
        self.assertFalse(response.context["nav_can_backoffice"])

    def test_superuser_accountant_has_backoffice_flag_only(self):
        self.client.force_login(make_accountant())
        response = self.client.get(reverse("admin:index"))
        self.assertFalse(response.context["nav_is_client"])
        self.assertTrue(response.context["nav_can_backoffice"])

    def test_non_superuser_accountant_has_no_backoffice_flag(self):
        self.client.force_login(make_plain_accountant())
        response = self.client.get(reverse("client_home"))
        self.assertFalse(response.context["nav_can_backoffice"])


class NavigationRenderingTests(TestCase):
    def test_client_sees_only_inicio_link(self):
        self.client.force_login(make_client_user())
        response = self.client.get(reverse("client_home"))
        self.assertContains(response, reverse("client_home"))
        self.assertContains(response, "Início")
        self.assertNotContains(response, reverse("admin:index"))

    def test_backoffice_user_sees_only_admin_link(self):
        self.client.force_login(make_accountant())
        response = self.client.get(reverse("admin:index"))
        self.assertContains(response, reverse("admin:index"))
        self.assertNotContains(response, reverse("client_home"))

    def test_anonymous_sees_no_internal_navigation(self):
        response = self.client.get(reverse("login"))
        self.assertNotContains(response, reverse("client_home"))
        self.assertNotContains(response, reverse("admin:index"))


@override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"])
class Custom404Tests(TestCase):
    def test_unknown_url_uses_custom_404_template(self):
        response = self.client.get("/rota-inexistente-para-teste/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")
        self.assertContains(response, "Página não encontrada", status_code=404)
