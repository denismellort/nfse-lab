"""Rotas do projeto.

Etapa 2: entrada por papel, login/logout por sessão e página inicial do
cliente. O Admin é servido pelo site restrito ``AccountantAdminSite`` (ver
``portal/apps.py``). As telas de solicitação de emissão entram na Etapa 3.
"""
from django.contrib import admin
from django.contrib.auth.views import LogoutView
from django.urls import path

from apps.accounts.views import ClientHomeView, RoleBasedLoginView, root_redirect

urlpatterns = [
    path("", root_redirect, name="root"),
    path("login/", RoleBasedLoginView.as_view(), name="login"),
    # LogoutView em Django 5.2 só responde a POST (GET retorna 405).
    path("logout/", LogoutView.as_view(), name="logout"),
    path("cliente/", ClientHomeView.as_view(), name="client_home"),
    path("admin/", admin.site.urls),
]
