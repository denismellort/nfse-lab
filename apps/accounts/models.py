from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class AccountUserManager(UserManager):
    """Garante que todo superusuário nasça com o papel de contador.

    ``self.model`` só é resolvido em tempo de execução (após a classe
    ``User`` estar totalmente definida), então a referência a
    ``self.model.Role.ACCOUNTANT`` abaixo é segura mesmo declarada antes de
    ``User``.
    """

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("role", self.model.Role.ACCOUNTANT)
        if extra_fields.get("role") != self.model.Role.ACCOUNTANT:
            raise ValueError("Superuser deve ter role=ACCOUNTANT.")
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    """Usuário do portal com papel explícito (contador ou cliente).

    O papel controla o acesso às telas nas próximas etapas. O vínculo do
    cliente com uma empresa fica em ``apps.companies.ClientProfile``.
    """

    class Role(models.TextChoices):
        ACCOUNTANT = "ACCOUNTANT", "Contador"
        CLIENT = "CLIENT", "Cliente"

    role = models.CharField(
        "papel",
        max_length=20,
        choices=Role.choices,
        default=Role.CLIENT,
    )

    objects = AccountUserManager()

    @property
    def is_accountant(self) -> bool:
        return self.role == self.Role.ACCOUNTANT

    @property
    def is_client(self) -> bool:
        return self.role == self.Role.CLIENT

    def __str__(self) -> str:
        return self.get_username()
