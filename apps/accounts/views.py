"""Views de identidade e acesso do portal.

- ``RoleBasedLoginView``: login por sessão (nativo), com destino padrão por
  papel; o tratamento seguro de ``next`` é herdado de ``RedirectURLMixin``.
- ``root_redirect``: ponto de entrada único que roteia por estado do usuário.

A página inicial do cliente (``client_home``) mora em
``apps.service_requests.views_client`` desde que ganhou solicitações
recentes — o nome da rota não mudou.
"""
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse_lazy

from apps.accounts.access import can_access_backoffice
from apps.accounts.forms import PortalAuthenticationForm


class RoleBasedLoginView(LoginView):
    """LoginView com destino padrão definido por papel.

    Sobrescreve apenas ``get_default_redirect_url()`` — o ``next`` seguro
    continua sendo validado e priorizado por ``RedirectURLMixin`` (proteção
    nativa contra open redirect). ``redirect_authenticated_user`` fica
    desabilitado de propósito: a raiz já roteia usuários autenticados.
    """

    template_name = "registration/login.html"
    authentication_form = PortalAuthenticationForm

    def get_default_redirect_url(self):
        user = self.request.user
        if user.is_client:
            return reverse_lazy("client_home")
        if can_access_backoffice(user):
            return reverse_lazy("admin:index")
        # ACCOUNTANT sem backoffice, papel desconhecido ou estado incoerente:
        # não concede acesso (403 controlado, sem loop pelo login do Admin).
        raise PermissionDenied


def root_redirect(request):
    """Ponto de entrada: roteia por estado do usuário, sem cadeias.

    - anônimo → login;
    - cliente → página do cliente;
    - contador superusuário (backoffice) → Admin;
    - ACCOUNTANT sem backoffice / estado incoerente → 403.
    """
    user = request.user
    if not user.is_authenticated:
        return redirect("login")
    if user.is_client:
        return redirect("client_home")
    if can_access_backoffice(user):
        return redirect("admin:index")
    raise PermissionDenied
