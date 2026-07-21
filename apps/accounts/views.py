"""Views de identidade e acesso do portal.

- ``RoleBasedLoginView``: login por sessão (nativo), com destino padrão por
  papel; o tratamento seguro de ``next`` é herdado de ``RedirectURLMixin``.
- ``ClientHomeView``: página inicial mínima do cliente (identificação + empresa
  vinculada); cliente sem vínculo recebe uma página controlada, nunca 500.
- ``root_redirect``: ponto de entrada único que roteia por estado do usuário.
"""
from django.contrib.auth.views import LoginView
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import TemplateView

from apps.accounts.access import RoleRequiredMixin, can_access_backoffice
from apps.accounts.forms import PortalAuthenticationForm
from apps.accounts.models import User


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


class ClientHomeView(RoleRequiredMixin, TemplateView):
    """Página inicial do cliente: mostra o usuário e a empresa vinculada.

    Cliente sem ``ClientProfile`` recebe uma página controlada (HTTP 200) —
    estado legítimo "aguardando vínculo" —, sem dados de outra empresa e sem
    traceback.
    """

    required_role = User.Role.CLIENT
    _no_company = False

    def get_template_names(self):
        if self._no_company:
            return ["accounts/no_company.html"]
        return ["accounts/client_home.html"]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        try:
            context["company"] = self.request.user.client_profile.company
        except ObjectDoesNotExist:
            self._no_company = True
        return context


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
