"""Rotas do projeto.

Na Etapa 1 apenas o Django Admin está exposto (backoffice inicial do contador).
As telas custom do cliente e da revisão entram em etapas seguintes.
"""
from django.contrib import admin
from django.urls import path

urlpatterns = [
    path("admin/", admin.site.urls),
]
