"""Rotas da jornada do cliente. Incluídas por ``portal/urls.py``."""
from django.urls import path

from apps.service_requests.views_client import (
    ClientHomeView,
    ClientPresetChoiceView,
    ClientRequestCreateView,
    ClientRequestDetailView,
    ClientRequestFixView,
    ClientRequestListView,
)

urlpatterns = [
    path("cliente/", ClientHomeView.as_view(), name="client_home"),
    path(
        "cliente/solicitacoes/",
        ClientRequestListView.as_view(),
        name="client_request_list",
    ),
    path(
        "cliente/solicitacoes/nova/",
        ClientPresetChoiceView.as_view(),
        name="client_preset_choice",
    ),
    path(
        "cliente/solicitacoes/nova/<int:preset_pk>/",
        ClientRequestCreateView.as_view(),
        name="client_request_create",
    ),
    path(
        "cliente/solicitacoes/<int:pk>/",
        ClientRequestDetailView.as_view(),
        name="client_request_detail",
    ),
    path(
        "cliente/solicitacoes/<int:pk>/corrigir/",
        ClientRequestFixView.as_view(),
        name="client_request_fix",
    ),
]
