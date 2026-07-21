from django.core.exceptions import ValidationError
from django.db import models

from apps.companies.models import Company


class Preset(models.Model):
    """Modelo de emissão configurado pelo contador para uma empresa.

    Define valores fixos e quais campos o cliente pode editar. Não contém
    detalhes fiscais (XML/DPS): apenas os dados de negócio do MVP.

    Nesta primeira vertical slice, tomador e competência são sempre
    informados pelo cliente — por isso não existem flags de editabilidade
    para esses dois campos.
    """

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name="presets",
    )
    name = models.CharField("nome", max_length=200)
    service_description = models.TextField("descrição do serviço")
    default_valor = models.DecimalField(
        "valor padrão",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    # Campos que o cliente pode editar ao criar uma solicitação.
    allow_edit_valor = models.BooleanField("permite editar valor", default=True)
    allow_edit_complemento = models.BooleanField(
        "permite editar complemento", default=False
    )

    active = models.BooleanField("ativo", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "preset"
        verbose_name_plural = "presets"
        ordering = ["company", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.company})"

    def clean(self):
        super().clean()
        if not self.allow_edit_valor and self.default_valor is None:
            raise ValidationError(
                {
                    "default_valor": (
                        "Obrigatório quando o cliente não pode editar o valor."
                    )
                }
            )
