"""Formulários de identidade do portal.

Política de backoffice (superuser-only) e estados válidos de usuário:

- ``PortalAuthenticationForm``: login com ``autocomplete`` apropriado.
- ``PortalUserCreationForm``: criação **segura** — o Admin só cria CLIENT comum
  (``role=CLIENT``, ``is_staff=False``, ``is_superuser=False``), à prova de POST
  adulterado. Contadores são criados por ``createsuperuser``.
- ``PortalUserChangeForm``: no formulário de alteração, impõe a coerência
  completa entre ``role``/``is_staff``/``is_superuser`` e impede transformar em
  ACCOUNTANT um usuário que já possua ``client_profile``.
"""
from django.contrib.auth.forms import (
    AdminUserCreationForm,
    AuthenticationForm,
    UserChangeForm,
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


def validate_role_permissions_coherence(role, is_staff, is_superuser):
    """Impõe os estados válidos de usuário (política superuser-only).

    - CLIENT: ``is_staff=False`` e ``is_superuser=False``;
    - ACCOUNTANT de backoffice: ``is_staff=True`` e ``is_superuser=True``.

    Rejeita as quatro combinações inválidas com mensagem clara.
    """
    if role == User.Role.CLIENT and is_staff:
        raise ValidationError(
            "Um usuário CLIENT não pode ter acesso à equipe (is_staff)."
        )
    if role == User.Role.CLIENT and is_superuser:
        raise ValidationError(
            "Um usuário CLIENT não pode ser superusuário."
        )
    if role == User.Role.ACCOUNTANT and not is_staff:
        raise ValidationError(
            "Um Contador de backoffice precisa de acesso à equipe (is_staff)."
        )
    if role == User.Role.ACCOUNTANT and not is_superuser:
        raise ValidationError(
            "Nesta fase, o backoffice é restrito a Contadores superusuários. "
            "Marque 'Superusuário' ou crie o contador via createsuperuser."
        )


class PortalUserCreationForm(AdminUserCreationForm):
    """Criação pelo Admin: gera **somente CLIENT comum**, ignorando qualquer
    tentativa de definir papel/permissões (defesa contra POST adulterado).

    Herda de ``AdminUserCreationForm`` (não do ``UserCreationForm`` genérico)
    para manter o campo ``usable_password`` que o ``add_fieldsets`` padrão do
    ``UserAdmin`` do Django 5.2 espera.
    """

    class Meta(AdminUserCreationForm.Meta):
        model = User
        fields = ("username",)

    def save(self, commit=True):
        user = super().save(commit=False)
        # Força os valores seguros, independentemente do que veio no POST.
        user.role = User.Role.CLIENT
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user


class PortalUserChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User

    def clean(self):
        cleaned = super().clean()
        role = cleaned.get("role")
        is_staff = cleaned.get("is_staff")
        is_superuser = cleaned.get("is_superuser")
        if role is not None and is_staff is not None and is_superuser is not None:
            validate_role_permissions_coherence(role, is_staff, is_superuser)
        # Impede transformar em ACCOUNTANT um usuário que já é cliente vinculado
        # (deixaria um ClientProfile órfão). hasattr evita import de companies.
        if (
            role == User.Role.ACCOUNTANT
            and self.instance.pk
            and hasattr(self.instance, "client_profile")
        ):
            raise ValidationError(
                "Este usuário possui vínculo de cliente (ClientProfile). "
                "Remova o vínculo antes de torná-lo Contador."
            )
        return cleaned
