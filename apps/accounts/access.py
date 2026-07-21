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
from django.core.exceptions import ImproperlyConfigured, ObjectDoesNotExist, PermissionDenied
from django.template.response import TemplateResponse

from apps.accounts.models import User


def can_access_backoffice(user) -> bool:
    """Fonte única de verdade do acesso ao backoffice.

    Política do MVP: **somente superusuários ACCOUNTANT** operam o backoffice.
    Permissões granulares para funcionários não superusuários ficam para uma
    etapa posterior. Protege três pontos, sem duplicar a regra em nenhum
    deles: o gate do ``AccountantAdminSite`` (Django Admin), o
    ``BackofficeRequiredMixin`` (interface própria de revisão do contador,
    fora do Admin) e o roteamento de login/raiz por papel.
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

    def check_role(self, request):
        """Valida autenticação e papel.

        Retorna ``None`` quando o acesso é permitido, ou a resposta que deve
        ser usada no lugar da view (ex.: redirecionamento ao login). Extraído
        de ``dispatch()`` para reuso por outros mixins (ex.:
        ``ClientCompanyMixin``) sem duplicar a regra.
        """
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
        return None

    def dispatch(self, request, *args, **kwargs):
        early_response = self.check_role(request)
        if early_response is not None:
            return early_response
        return super().dispatch(request, *args, **kwargs)


class BackofficeRequiredMixin(AccessMixin):
    """Exige acesso ao backoffice, delegando a ``can_access_backoffice``.

    Não duplica a regra de autorização: anônimo é enviado ao login
    (preservando ``next``); autenticado sem acesso ao backoffice recebe
    ``PermissionDenied`` (403) — inclusive CLIENT e ACCOUNTANT não
    superusuário.
    """

    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return self.handle_no_permission()
        if not can_access_backoffice(user):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


class ClientCompanyMixin(RoleRequiredMixin):
    """Exige papel CLIENT e resolve a empresa vinculada, no servidor.

    Reutiliza ``RoleRequiredMixin.check_role`` em vez de duplicar a regra de
    acesso. Cliente autenticado sem ``ClientProfile`` recebe
    ``accounts/no_company.html`` com HTTP 200 — estado legítimo "aguardando
    vínculo", nunca 500 e nunca dados de outra empresa — sem chegar a
    executar ``get()``/``post()`` da view concreta. Views que usam este
    mixin acessam a empresa resolvida via ``self.company``.
    """

    required_role = User.Role.CLIENT
    company = None

    def dispatch(self, request, *args, **kwargs):
        early_response = self.check_role(request)
        if early_response is not None:
            return early_response
        try:
            self.company = request.user.client_profile.company
        except ObjectDoesNotExist:
            return TemplateResponse(request, "accounts/no_company.html", {})
        return super(RoleRequiredMixin, self).dispatch(request, *args, **kwargs)
