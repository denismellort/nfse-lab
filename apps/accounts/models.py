from django.contrib.auth.models import AbstractUser
from django.db import models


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

    @property
    def is_accountant(self) -> bool:
        return self.role == self.Role.ACCOUNTANT

    @property
    def is_client(self) -> bool:
        return self.role == self.Role.CLIENT

    def __str__(self) -> str:
        return self.get_username()
