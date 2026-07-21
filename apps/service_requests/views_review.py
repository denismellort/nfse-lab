"""Jornada do contador: fila, detalhe, aprovar e devolver — fora do Admin.

Nenhuma view manipula ``status`` ou cria ``ReviewEvent`` diretamente: tudo
passa por :mod:`apps.service_requests.services`. Fila e detalhe usam a FK
própria ``EmissionRequest.company`` (nunca ``preset__company``); o contador
enxerga solicitações de todas as empresas por definição de papel, atrás do
gate ``BackofficeRequiredMixin``.
"""
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.views.generic import DetailView, ListView

from apps.accounts.access import BackofficeRequiredMixin
from apps.companies.models import Company
from apps.service_requests import services
from apps.service_requests.domain import InvalidTransition, MissingReviewNote, Status
from apps.service_requests.forms_review import ReturnForFixForm
from apps.service_requests.models import EmissionRequest


def _event_rows(emission_request):
    return [
        {
            "actor": event.actor,
            "action": event.get_action_display(),
            "note": event.note,
            "timestamp": event.created_at,
        }
        for event in emission_request.events.all()
    ]


def _detail_context(emission_request, return_form=None):
    return {
        "emission_request": emission_request,
        "events": _event_rows(emission_request),
        "can_review": emission_request.status == Status.AGUARDANDO_REVISAO,
        "return_form": return_form or ReturnForFixForm(),
    }


class ReviewQueueView(BackofficeRequiredMixin, ListView):
    """Fila operacional: somente solicitações aguardando revisão.

    O único filtro essencial é por empresa; o status da fila é fixo
    (AGUARDANDO_REVISAO) — a fila é uma lista de trabalho pendente, não um
    navegador geral de status. Um ``empresa`` inválido (não numérico) é
    ignorado e cai no default (todas as empresas), nunca 500.
    """

    template_name = "service_requests/review_queue.html"
    context_object_name = "requests"
    paginate_by = 10

    def get_queryset(self):
        queryset = (
            EmissionRequest.objects.filter(status=Status.AGUARDANDO_REVISAO)
            .select_related("company")
            .order_by("created_at")
        )
        company_id = self.request.GET.get("empresa", "")
        if company_id.isdigit():
            queryset = queryset.filter(company_id=int(company_id))
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["companies"] = Company.objects.order_by("name")
        context["selected_empresa"] = self.request.GET.get("empresa", "")
        params = self.request.GET.copy()
        params.pop("page", None)
        context["extra_query"] = f"{params.urlencode()}&" if params else ""
        return context


class ReviewDetailView(BackofficeRequiredMixin, DetailView):
    """Detalhe consultável em qualquer estado; ações só em AGUARDANDO_REVISAO."""

    template_name = "service_requests/review_detail.html"
    context_object_name = "emission_request"

    def get_queryset(self):
        return EmissionRequest.objects.select_related(
            "company", "preset"
        ).prefetch_related("events__actor")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(_detail_context(self.object))
        return context


class ReviewApproveView(BackofficeRequiredMixin, View):
    """Aprova a solicitação. Só define ``post`` — GET responde 405."""

    def post(self, request, pk):
        with transaction.atomic():
            emission_request = get_object_or_404(
                EmissionRequest.objects.select_for_update(), pk=pk
            )
            try:
                services.approve(emission_request, request.user)
            except InvalidTransition:
                messages.error(request, "Esta solicitação já mudou de estado.")
                return redirect("review_detail", pk=pk)
        messages.success(request, "Solicitação aprovada.")
        return redirect("review_detail", pk=pk)


class ReviewReturnView(BackofficeRequiredMixin, View):
    """Devolve a solicitação com motivo obrigatório. Só define ``post``."""

    def post(self, request, pk):
        form = ReturnForFixForm(request.POST)
        with transaction.atomic():
            emission_request = get_object_or_404(
                EmissionRequest.objects.select_for_update(), pk=pk
            )
            if not form.is_valid():
                return render(
                    request,
                    "service_requests/review_detail.html",
                    _detail_context(emission_request, return_form=form),
                )
            try:
                services.return_for_fix(
                    emission_request, request.user, form.cleaned_data["motivo"]
                )
            except (InvalidTransition, MissingReviewNote):
                messages.error(request, "Esta solicitação já mudou de estado.")
                return redirect("review_detail", pk=pk)
        messages.success(request, "Solicitação devolvida para correção.")
        return redirect("review_detail", pk=pk)
