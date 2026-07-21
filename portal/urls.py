"""Rotas do projeto.

Entrada por papel, login/logout por sessão, a jornada de solicitação do
cliente (``apps.service_requests.urls_client``) e a jornada de revisão do
contador (``apps.service_requests.urls_review``). O Admin é servido pelo site
restrito ``AccountantAdminSite`` (ver ``portal/apps.py``).
"""
from django.contrib import admin
from django.contrib.auth.views import LogoutView
from django.urls import include, path

from apps.accounts.views import RoleBasedLoginView, root_redirect

urlpatterns = [
    path("", root_redirect, name="root"),
    path("login/", RoleBasedLoginView.as_view(), name="login"),
    # LogoutView em Django 5.2 só responde a POST (GET retorna 405).
    path("logout/", LogoutView.as_view(), name="logout"),
    path("", include("apps.service_requests.urls_client")),
    path("", include("apps.service_requests.urls_review")),
    path("admin/", admin.site.urls),
]
