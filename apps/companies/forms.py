"""Formulários administrativos do módulo de empresas."""
from django import forms
from django.core.exceptions import ValidationError

from apps.accounts.models import User
from apps.companies.models import ClientProfile


class ClientProfileAdminForm(forms.ModelForm):
    """Vínculo cliente↔empresa: o campo ``user`` lista apenas usuários CLIENT.

    A validação também rejeita explicitamente um usuário ACCOUNTANT, cobrindo o
    caso em que o valor chega por outro caminho que não o queryset filtrado.
    """

    class Meta:
        model = ClientProfile
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "user" in self.fields:
            self.fields["user"].queryset = User.objects.filter(
                role=User.Role.CLIENT
            )

    def clean_user(self):
        user = self.cleaned_data.get("user")
        if user is not None and user.role != User.Role.CLIENT:
            raise ValidationError(
                "Apenas usuários com papel Cliente podem ter perfil de cliente."
            )
        return user
