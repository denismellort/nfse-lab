"""Site administrativo do portal.

O Django Admin é a ferramenta interna do contador. O acesso é restrito por um
gate central e defensivo: `can_access_backoffice` exige usuário ativo, com
``is_staff``, **superusuário** e com papel de contador. Isso garante que um
CLIENT nunca entre no Admin (mesmo com ``is_staff=True`` acidental) e que um
ACCOUNTANT não superusuário também não entre — a política do MVP restringe o
backoffice a superusuários ACCOUNTANT.

A coerência entre ``role``/``is_staff``/``is_superuser`` também é imposta na
origem, pelos formulários administrativos de usuário; este gate é a segunda
linha de defesa e a mesma regra usada no roteamento de login/raiz.
"""
from django.contrib.admin import AdminSite

from apps.accounts.access import can_access_backoffice


class AccountantAdminSite(AdminSite):
    """Admin acessível apenas a superusuários ACCOUNTANT ativos."""

    def has_permission(self, request):
        return can_access_backoffice(request.user)
