from django.conf import settings
from django.db import models

from apps.presets.models import Preset
from apps.service_requests.domain import Action, Status


class EmissionRequest(models.Model):
    """Solicitação de emissão criada pelo cliente a partir de um preset.

    Não é documento fiscal no MVP: qualquer prévia é marcada como sem valor
    fiscal na interface. A empresa da solicitação é sempre derivada de
    ``preset.company`` — não existe um campo de empresa independente, para
    evitar que a solicitação aponte para uma empresa diferente da do preset
    escolhido.
    """

    preset = models.ForeignKey(
        Preset, on_delete=models.PROTECT, related_name="requests"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="requests",
    )
    tomador = models.CharField("tomador", max_length=200)
    valor = models.DecimalField("valor", max_digits=12, decimal_places=2)
    competencia = models.DateField("competência")
    complemento = models.TextField("complemento", blank=True)
    status = models.CharField(
        max_length=32,
        choices=Status.choices,
        default=Status.RASCUNHO,
    )
    review_note = models.TextField("motivo da devolução", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "solicitação de emissão"
        verbose_name_plural = "solicitações de emissão"
        ordering = ["-created_at"]

    @property
    def company(self):
        return self.preset.company

    def __str__(self) -> str:
        return f"Solicitação #{self.pk} — {self.get_status_display()}"


class ReviewEvent(models.Model):
    """Registro de histórico: cada envio, aprovação ou devolução."""

    request = models.ForeignKey(
        EmissionRequest, on_delete=models.CASCADE, related_name="events"
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="review_events",
    )
    action = models.CharField(max_length=32, choices=Action.choices)
    note = models.TextField("observação", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "evento de revisão"
        verbose_name_plural = "eventos de revisão"
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"{self.get_action_display()} em #{self.request_id}"
