"""Controle de acesso por papel reutilizável pelas views do portal.

``RoleRequiredMixin`` é o único ponto de decisão de acesso por view. Baseado em
``AccessMixin``, ele resolve autenticação e papel em ``dispatch()`` numa ordem
determinística — sem depender da composição/ordem de vários mixins:

- usuário anônimo → ``handle_no_permission()`` (redireciona ao login,
  preservando ``next``);
- usuário autenticado com papel incorreto → ``PermissionDenied`` (403).

As próximas etapas reutilizam este mixin para proteger novas telas.
"""
from django.contrib.auth.mixins import AccessMixin
from django.core.exceptions import ImproperlyConfigured, PermissionDenied


def can_access_backoffice(user) -> bool:
    """Fonte única de verdade do acesso ao backoffice (Admin).

    Política do MVP: **somente superusuários ACCOUNTANT** operam o backoffice.
    Permissões granulares para funcionários não superusuários ficam para uma
    etapa posterior. Usada pelo gate do ``AccountantAdminSite`` e pelo
    roteamento de login/raiz, evitando duplicar a regra.
    """
    return bool(
        user.is_active
        and user.is_staff
        and user.is_superuser
        and getattr(user, "is_accountant", False)
    )


class RoleRequiredMixin(AccessMixin):
    """Exige que o usuário esteja autenticado e tenha ``required_role``."""

    required_role: str | None = None

    def dispatch(self, request, *args, **kwargs):
        if self.required_role is None:
            raise ImproperlyConfigured(
                f"{type(self).__name__} precisa definir 'required_role'."
            )
        user = request.user
        if not user.is_authenticated:
            # Anônimo: redireciona ao login preservando 'next'.
            return self.handle_no_permission()
        if user.role != self.required_role:
            # Autenticado, mas com papel incorreto: acesso negado (403).
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)
