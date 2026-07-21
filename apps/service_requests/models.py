from django.conf import settings
from django.db import models

from apps.companies.models import Company
from apps.presets.models import Preset
from apps.service_requests.domain import Action, Status


class EmissionRequest(models.Model):
    """Solicitação de emissão criada pelo cliente a partir de um preset.

    Não é documento fiscal no MVP: qualquer prévia é marcada como sem valor
    fiscal na interface. ``company`` é uma FK própria e estável, definida
    exclusivamente pelo servidor no momento da criação (``preset.company``
    naquele instante) — nunca vem de formulário e nunca é reescrita depois,
    para que mover ou editar o preset não altere a empresa de solicitações já
    criadas. ``preset_name``, ``service_description`` e as duas flags de
    editabilidade são um snapshot do preset no momento da criação, pelo mesmo
    motivo: editar o preset depois não deve reinterpretar solicitações
    antigas.
    """

    company = models.ForeignKey(
        Company, on_delete=models.PROTECT, related_name="emission_requests"
    )
    preset = models.ForeignKey(
        Preset, on_delete=models.PROTECT, related_name="requests"
    )
    preset_name = models.CharField("nome do preset", max_length=200)
    service_description = models.TextField("descrição do serviço")
    allow_edit_valor_snapshot = models.BooleanField("permitia editar valor")
    allow_edit_complemento_snapshot = models.BooleanField(
        "permitia editar complemento"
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
