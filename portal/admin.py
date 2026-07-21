"""Site administrativo do portal.

O Django Admin é a ferramenta interna do contador. O acesso é restrito por um
gate central e defensivo: além de ``is_active`` e ``is_staff`` (exigidos pelo
Admin padrão), o usuário precisa ser contador. Isso garante que um CLIENT nunca
entre no Admin, mesmo em um estado incoerente (por exemplo, ``is_staff=True``
definido por engano).

A coerência entre ``role`` e ``is_staff`` também é imposta na origem, pelo
formulário administrativo de usuário; este gate é a segunda linha de defesa.
"""
from django.contrib.admin import AdminSite


class AccountantAdminSite(AdminSite):
    """Admin acessível apenas a contadores ativos com ``is_staff``."""

    def has_permission(self, request):
        user = request.user
        return bool(
            user.is_active
            and user.is_staff
            and getattr(user, "is_accountant", False)
        )
