from django.conf import settings
from django.db import models


class Company(models.Model):
    """Empresa prestadora atendida pelo escritório.

    O CNPJ é armazenado como texto livre nesta fase: não há validação nem
    consulta fiscal no MVP.
    """

    name = models.CharField("razão social", max_length=200)
    cnpj = models.CharField("CNPJ", max_length=32, blank=True)
    active = models.BooleanField("ativa", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "empresa"
        verbose_name_plural = "empresas"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class ClientProfile(models.Model):
    """Vincula um usuário cliente a uma empresa."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="client_profile",
    )
    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="client_profiles",
    )

    class Meta:
        verbose_name = "perfil de cliente"
        verbose_name_plural = "perfis de cliente"

    def __str__(self) -> str:
        return f"{self.user} @ {self.company}"
