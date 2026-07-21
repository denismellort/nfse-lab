"""Testes de login, logout, redirecionamento por papel e página do cliente."""
from django.test import Client, TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.companies.models import ClientProfile, Company


def make_client_user(username="cliente", **extra):
    return User.objects.create_user(
        username=username,
        email=f"{username}@example.invalid",
        password="senha-segura-123",
        role=User.Role.CLIENT,
        **extra,
    )


def make_accountant(username="contador"):
    """Contador de backoffice = superusuário ACCOUNTANT (política superuser-only)."""
    return User.objects.create_superuser(
        username=username,
        email=f"{username}@example.invalid",
        password="senha-segura-123",
    )


def make_plain_accountant(username="contador.simples"):
    """ACCOUNTANT com is_staff mas NÃO superusuário: sem acesso ao backoffice."""
    return User.objects.create_user(
        username=username,
        email=f"{username}@example.invalid",
        password="senha-segura-123",
        role=User.Role.ACCOUNTANT,
        is_staff=True,
    )


class LoginPageTests(TestCase):
    def test_get_login_returns_200(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)

    def test_login_uses_expected_template(self):
        response = self.client.get(reverse("login"))
        self.assertTemplateUsed(response, "registration/login.html")

    def test_login_form_has_csrf(self):
        response = self.client.get(reverse("login"))
        self.assertContains(response, "csrfmiddlewaretoken")

    def test_login_inputs_have_autocomplete(self):
        response = self.client.get(reverse("login"))
        self.assertContains(response, 'autocomplete="username"')
        self.assertContains(response, 'autocomplete="current-password"')


class LoginBehaviorTests(TestCase):
    def setUp(self):
        self.client_user = make_client_user()

    def test_valid_credentials_authenticate(self):
        response = self.client.post(
            reverse("login"),
            {"username": "cliente", "password": "senha-segura-123"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_invalid_credentials_do_not_authenticate(self):
        response = self.client.post(
            reverse("login"),
            {"username": "cliente", "password": "errada"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertTrue(response.context["form"].errors)

    def test_error_message_does_not_reveal_user_existence(self):
        wrong_password = self.client.post(
            reverse("login"),
            {"username": "cliente", "password": "errada"},
        )
        unknown_user = self.client.post(
            reverse("login"),
            {"username": "nao-existe", "password": "errada"},
        )
        self.assertEqual(
            wrong_password.context["form"].non_field_errors(),
            unknown_user.context["form"].non_field_errors(),
        )

    def test_inactive_user_cannot_authenticate(self):
        make_client_user(username="inativo", is_active=False)
        response = self.client.post(
            reverse("login"),
            {"username": "inativo", "password": "senha-segura-123"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_already_authenticated_get_is_predictable(self):
        # redirect_authenticated_user está desabilitado: a página de login
        # continua acessível (200), sem loop de redirecionamento.
        self.client.force_login(self.client_user)
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)


class LoginRedirectByRoleTests(TestCase):
    def test_accountant_lands_on_admin(self):
        make_accountant()
        response = self.client.post(
            reverse("login"),
            {"username": "contador", "password": "senha-segura-123"},
        )
        self.assertRedirects(
            response, reverse("admin:index"), target_status_code=200
        )

    def test_client_lands_on_client_home(self):
        make_client_user()
        response = self.client.post(
            reverse("login"),
            {"username": "cliente", "password": "senha-segura-123"},
        )
        self.assertRedirects(
            response, reverse("client_home"), target_status_code=200
        )

    def test_unknown_role_is_denied(self):
        User.objects.create_user(
            username="estranho",
            email="estranho@example.invalid",
            password="senha-segura-123",
            role="DESCONHECIDO",
        )
        response = self.client.post(
            reverse("login"),
            {"username": "estranho", "password": "senha-segura-123"},
        )
        self.assertEqual(response.status_code, 403)

    def test_non_superuser_accountant_is_denied_on_login(self):
        # ACCOUNTANT com is_staff mas sem is_superuser não tem backoffice:
        # 403 controlado, sem loop pelo login do Admin.
        make_plain_accountant()
        response = self.client.post(
            reverse("login"),
            {"username": "contador.simples", "password": "senha-segura-123"},
        )
        self.assertEqual(response.status_code, 403)


class NextParameterTests(TestCase):
    def setUp(self):
        make_client_user()

    def test_safe_internal_next_is_respected(self):
        response = self.client.post(
            reverse("login") + f"?next={reverse('client_home')}",
            {"username": "cliente", "password": "senha-segura-123"},
        )
        self.assertRedirects(
            response, reverse("client_home"), target_status_code=200
        )

    def test_external_next_is_rejected(self):
        response = self.client.post(
            reverse("login") + "?next=https://evil.example/phish",
            {"username": "cliente", "password": "senha-segura-123"},
        )
        # Ignora o next inseguro e cai no destino padrão por papel.
        self.assertRedirects(
            response, reverse("client_home"), target_status_code=200
        )

    def test_next_to_admin_does_not_cross_role_boundary(self):
        login_response = self.client.post(
            reverse("login") + f"?next={reverse('admin:index')}",
            {"username": "cliente", "password": "senha-segura-123"},
        )
        # O next interno é aceito, mas o destino (Admin) barra o CLIENT.
        self.assertEqual(login_response.status_code, 302)
        admin_response = self.client.get(reverse("admin:index"))
        self.assertNotEqual(admin_response.status_code, 500)
        self.assertEqual(admin_response.status_code, 302)
        self.assertIn("/admin/login/", admin_response.url)


class RootRedirectTests(TestCase):
    def test_anonymous_goes_to_login(self):
        response = self.client.get(reverse("root"))
        self.assertRedirects(
            response, reverse("login"), target_status_code=200
        )

    def test_accountant_goes_to_admin(self):
        self.client.force_login(make_accountant())
        response = self.client.get(reverse("root"))
        self.assertRedirects(
            response, reverse("admin:index"), target_status_code=200
        )

    def test_client_goes_to_client_home(self):
        self.client.force_login(make_client_user())
        response = self.client.get(reverse("root"))
        self.assertRedirects(
            response, reverse("client_home"), target_status_code=200
        )

    def test_unknown_role_is_denied(self):
        user = User.objects.create_user(
            username="estranho",
            email="estranho@example.invalid",
            password="senha-segura-123",
            role="DESCONHECIDO",
        )
        self.client.force_login(user)
        response = self.client.get(reverse("root"))
        self.assertEqual(response.status_code, 403)

    def test_non_superuser_accountant_is_denied(self):
        self.client.force_login(make_plain_accountant())
        response = self.client.get(reverse("root"))
        self.assertEqual(response.status_code, 403)


class LogoutTests(TestCase):
    def setUp(self):
        self.user = make_client_user()

    def test_post_logs_out_and_redirects_to_login(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("logout"))
        self.assertRedirects(
            response, reverse("login"), target_status_code=200
        )
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_get_does_not_log_out(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("logout"))
        self.assertEqual(response.status_code, 405)
        # Sessão intacta: página protegida continua acessível.
        protected = self.client.get(reverse("client_home"))
        self.assertEqual(protected.status_code, 200)

    def test_protected_page_requires_login_after_logout(self):
        self.client.force_login(self.user)
        self.client.post(reverse("logout"))
        response = self.client.get(reverse("client_home"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)


class ClientHomeTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(
            name="Empresa Exemplo", cnpj="00.000.000/0000-00"
        )
        self.other_company = Company.objects.create(
            name="Outra Empresa", cnpj="00.000.000/0000-00"
        )
        self.client_user = make_client_user()
        ClientProfile.objects.create(
            user=self.client_user, company=self.company
        )

    def test_anonymous_is_redirected_to_login_with_next(self):
        response = self.client.get(reverse("client_home"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)
        self.assertIn("next=", response.url)

    def test_client_with_profile_sees_own_company(self):
        self.client.force_login(self.client_user)
        response = self.client.get(reverse("client_home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Empresa Exemplo")
        self.assertNotContains(response, "Outra Empresa")

    def test_accountant_cannot_access_client_home(self):
        accountant = make_accountant()
        self.client.force_login(accountant)
        response = self.client.get(reverse("client_home"))
        self.assertEqual(response.status_code, 403)

    def test_client_without_profile_gets_controlled_page(self):
        orphan = make_client_user(username="sem.vinculo")
        self.client.force_login(orphan)
        response = self.client.get(reverse("client_home"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/no_company.html")
        self.assertNotContains(response, "Empresa Exemplo")
        self.assertNotContains(response, "Outra Empresa")


class CsrfProtectionTests(TestCase):
    """Comprova a proteção CSRF de fato, com Client(enforce_csrf_checks=True).

    O TestCase.client padrão desativa as checagens de CSRF para simplificar
    testes de view; aqui usamos um client separado que as mantém ativas, como
    a documentação do Django recomenda para validar a proteção real.
    """

    def setUp(self):
        self.csrf_client = Client(enforce_csrf_checks=True)
        self.user = make_client_user()

    def _get_csrf_token(self, url):
        response = self.csrf_client.get(url)
        return response.cookies["csrftoken"].value

    def test_login_post_without_token_is_forbidden(self):
        response = self.csrf_client.post(
            reverse("login"),
            {"username": "cliente", "password": "senha-segura-123"},
        )
        self.assertEqual(response.status_code, 403)

    def test_login_post_with_valid_token_succeeds(self):
        token = self._get_csrf_token(reverse("login"))
        response = self.csrf_client.post(
            reverse("login"),
            {
                "username": "cliente",
                "password": "senha-segura-123",
                "csrfmiddlewaretoken": token,
            },
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 302)

    def test_logout_post_without_token_is_forbidden_and_session_persists(self):
        self.csrf_client.force_login(self.user)
        response = self.csrf_client.post(reverse("logout"))
        self.assertEqual(response.status_code, 403)
        # Sessão intacta: página protegida continua acessível.
        protected = self.csrf_client.get(reverse("client_home"))
        self.assertEqual(protected.status_code, 200)

    def test_logout_post_with_valid_token_ends_session(self):
        self.csrf_client.force_login(self.user)
        token = self._get_csrf_token(reverse("client_home"))
        response = self.csrf_client.post(
            reverse("logout"),
            {"csrfmiddlewaretoken": token},
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 302)
        protected = self.csrf_client.get(reverse("client_home"))
        self.assertEqual(protected.status_code, 302)
        self.assertIn(reverse("login"), protected.url)
