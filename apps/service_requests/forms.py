"""Formulário único de criação e correção de solicitações de emissão."""
from decimal import Decimal

from django import forms
from django.core.validators import MinValueValidator

from apps.service_requests.models import EmissionRequest


class EmissionRequestForm(forms.ModelForm):
    """ModelForm dirigido por flags explícitas de editabilidade.

    Na criação, as flags vêm do preset ativo escolhido; na correção, das
    flags SNAPSHOT gravadas na própria solicitação. Um campo não permitido é
    **removido** do formulário — não apenas desabilitado — de forma que um
    POST adulterado para ele seja ignorado pela própria construção do
    Django, sem depender de validação adicional na view.

    ``status``, ``company``, ``preset``, ``created_by`` e o ator do evento
    nunca são campos deste formulário: são definidos exclusivamente pelos
    serviços de domínio (``create_and_submit``/``update_and_resubmit``).
    """

    class Meta:
        model = EmissionRequest
        fields = ["tomador", "competencia", "valor", "complemento"]
        widgets = {
            # format="%Y-%m-%d": o widget HTML5 type="date" exige o valor do
            # atributo value em ISO 8601, mas o formato de data pt-br do
            # Django ("d/m/Y") não é compatível — sem isto, o navegador
            # descarta o valor inicial e o campo aparece vazio ao corrigir.
            "competencia": forms.DateInput(
                attrs={"type": "date"}, format="%Y-%m-%d"
            ),
        }
        labels = {
            "competencia": "Competência (data de referência)",
        }

    def __init__(self, *args, allow_valor: bool, allow_complemento: bool, **kwargs):
        super().__init__(*args, **kwargs)
        if allow_valor:
            self.fields["valor"].validators.append(MinValueValidator(Decimal("0.01")))
        else:
            del self.fields["valor"]
        if not allow_complemento:
            del self.fields["complemento"]
