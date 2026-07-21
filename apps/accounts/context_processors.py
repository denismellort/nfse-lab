"""Context processor de navegação do portal.

Expõe apenas as flags que ``templates/base.html`` precisa para decidir qual
link de navegação mostrar. A regra de autorização do backoffice não é
duplicada aqui: reutiliza ``can_access_backoffice``.
"""
from apps.accounts.access import can_access_backoffice


def portal_navigation(request):
    """Flags de navegação por papel, seguras para usuário anônimo."""
    user = getattr(request, "user", None)
    authenticated = bool(user and user.is_authenticated)
    return {
        "nav_is_client": authenticated and getattr(user, "is_client", False),
        "nav_can_backoffice": authenticated and can_access_backoffice(user),
    }
