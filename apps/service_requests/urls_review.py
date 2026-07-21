"""Rotas da jornada de revisão do contador. Incluídas por ``portal/urls.py``."""
from django.urls import path

from apps.service_requests.views_review import (
    ReviewApproveView,
    ReviewDetailView,
    ReviewQueueView,
    ReviewReturnView,
)

urlpatterns = [
    path("revisao/", ReviewQueueView.as_view(), name="review_queue"),
    path("revisao/<int:pk>/", ReviewDetailView.as_view(), name="review_detail"),
    path(
        "revisao/<int:pk>/aprovar/",
        ReviewApproveView.as_view(),
        name="review_approve",
    ),
    path(
        "revisao/<int:pk>/devolver/",
        ReviewReturnView.as_view(),
        name="review_return",
    ),
]
