"""Formulários de identidade do portal.

- ``PortalAuthenticationForm``: login com ``autocomplete`` apropriado.
- ``PortalUserCreationForm`` / ``PortalUserChangeForm``: formulários do Admin que
  impõem a coerência entre ``role`` e ``is_staff`` (ver política em
  ``portal/admin.py`` e no plano da Etapa 2).
"""
from django.contrib.auth.forms import (
    AuthenticationForm,
    UserChangeForm,
    UserCreationForm,
)
from django.core.exceptions import ValidationError

from apps.accounts.models import User


class PortalAuthenticationForm(AuthenticationForm):
    """AuthenticationForm nativa com ``autocomplete`` explícito nos campos."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"autocomplete": "username", "autofocus": True}
        )
        self.fields["password"].widget.attrs.update(
            {"autocomplete": "current-password"}
        )


def validate_role_staff_coherence(role, is_staff):
    """Impõe a coerência role↔is_staff nos dois sentidos.

    - CLIENT exige ``is_staff=False``;
    - ACCOUNTANT exige ``is_staff=True``.
    """
    if role == User.Role.CLIENT and is_staff:
        raise ValidationError(
            "Um usuário CLIENT não pode ter acesso à equipe (is_staff). "
            "Desmarque 'Membro da equipe' ou defina o papel como Contador."
        )
    if role == User.Role.ACCOUNTANT and not is_staff:
        raise ValidationError(
            "Um usuário Contador precisa de acesso à equipe (is_staff) para "
            "operar o backoffice. Marque 'Membro da equipe'."
        )


class _RoleStaffCleanMixin:
    def clean(self):
        cleaned = super().clean()
        role = cleaned.get("role")
        is_staff = cleaned.get("is_staff")
        # Só valida quando ambos os campos participam do formulário.
        if role is not None and is_staff is not None:
            validate_role_staff_coherence(role, is_staff)
        return cleaned


class PortalUserCreationForm(_RoleStaffCleanMixin, UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "role", "is_staff")


class PortalUserChangeForm(_RoleStaffCleanMixin, UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User
