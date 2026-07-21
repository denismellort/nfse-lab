"""Testes das regras de identidade e acesso."""
from django.test import TestCase

from apps.accounts.models import User


class SuperuserRoleTests(TestCase):
    def test_create_superuser_defaults_to_accountant_role(self):
        user = User.objects.create_superuser(
            username="contador.raiz",
            email="contador.raiz@example.invalid",
            password="senha-segura-123",
        )
        self.assertEqual(user.role, User.Role.ACCOUNTANT)
        self.assertTrue(user.is_superuser)

    def test_create_user_still_defaults_to_client_role(self):
        user = User.objects.create_user(
            username="cliente.comum",
            email="cliente.comum@example.invalid",
            password="senha-segura-123",
        )
        self.assertEqual(user.role, User.Role.CLIENT)
