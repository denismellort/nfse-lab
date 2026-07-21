"""Jornada do cliente: home, presets, criação, lista, detalhe e correção.

Nenhuma view manipula ``status``/``company``/histórico diretamente — tudo
passa por :mod:`apps.service_requests.services`. Toda queryset nasce da
empresa resolvida por :class:`apps.accounts.access.ClientCompanyMixin`.
"""
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.views.generic import DetailView, ListView, TemplateView

from apps.accounts.access import ClientCompanyMixin
from apps.presets.models import Preset
from apps.service_requests import services
from apps.service_requests.domain import (
    EDITABLE_STATUSES,
    InactiveCompany,
    InactivePreset,
    InvalidTransition,
)
from apps.service_requests.forms import EmissionRequestForm
from apps.service_requests.models import EmissionRequest


def _active_presets(company):
    return Preset.objects.filter(company=company, active=True, company__active=True)


def _own_requests(company):
    return EmissionRequest.objects.filter(company=company)


class ClientHomeView(ClientCompanyMixin, TemplateView):
    """Página inicial do cliente: empresa, 5 solicitações recentes e CTA."""

    template_name = "accounts/client_home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["company"] = self.company
        context["recent_requests"] = _own_requests(self.company)[:5]
        return context


class ClientRequestListView(ClientCompanyMixin, ListView):
    """Histórico paginado das solicitações da empresa do cliente."""

    template_name = "service_requests/client_request_list.html"
    context_object_name = "requests"
    paginate_by = 10

    def get_queryset(self):
        return _own_requests(self.company)


class ClientPresetChoiceView(ClientCompanyMixin, ListView):
    """Presets ativos disponíveis, de empresa ativa, para nova solicitação."""

    template_name = "service_requests/client_preset_choice.html"
    context_object_name = "presets"

    def get_queryset(self):
        return _active_presets(self.company)


class ClientRequestCreateView(ClientCompanyMixin, View):
    """Escolhido o preset, cliente preenche e envia numa ação única."""

    template_name = "service_requests/client_request_create.html"

    def _get_preset(self, preset_pk):
        return get_object_or_404(_active_presets(self.company), pk=preset_pk)

    def get(self, request, preset_pk):
        preset = self._get_preset(preset_pk)
        form = EmissionRequestForm(
            allow_valor=preset.allow_edit_valor,
            allow_complemento=preset.allow_edit_complemento,
            initial={"valor": preset.default_valor} if preset.allow_edit_valor else None,
        )
        return render(
            request, self.template_name, {"form": form, "preset": preset}
        )

    def post(self, request, preset_pk):
        preset = self._get_preset(preset_pk)
        form = EmissionRequestForm(
            request.POST,
            allow_valor=preset.allow_edit_valor,
            allow_complemento=preset.allow_edit_complemento,
        )
        if not form.is_valid():
            return render(
                request, self.template_name, {"form": form, "preset": preset}
            )
        try:
            emission_request = services.create_and_submit(
                preset,
                request.user,
                tomador=form.cleaned_data["tomador"],
                competencia=form.cleaned_data["competencia"],
                valor=form.cleaned_data.get("valor"),
                complemento=form.cleaned_data.get("complemento", ""),
            )
        except (InactivePreset, InactiveCompany) as exc:
            messages.error(request, str(exc))
            return redirect("client_preset_choice")
        messages.success(request, "Solicitação enviada para revisão.")
        return redirect("client_request_detail", pk=emission_request.pk)


class ClientRequestDetailView(ClientCompanyMixin, DetailView):
    """Prévia (sem valor fiscal) com snapshot, status e histórico."""

    template_name = "service_requests/client_request_detail.html"
    context_object_name = "emission_request"

    def get_queryset(self):
        return _own_requests(self.company).prefetch_related("events__actor")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["events"] = [
            {
                "actor": event.actor,
                "action": event.get_action_display(),
                "note": event.note,
                "timestamp": event.created_at,
            }
            for event in self.object.events.all()
        ]
        return context


class ClientRequestFixView(ClientCompanyMixin, View):
    """Corrige e reenvia uma solicitação DEVOLVIDA (flags do snapshot)."""

    template_name = "service_requests/client_request_fix.html"

    def _editable_queryset(self):
        return EmissionRequest.objects.filter(
            company=self.company,
            status__in=EDITABLE_STATUSES,
            company__active=True,
        )

    def get(self, request, pk):
        emission_request = get_object_or_404(self._editable_queryset(), pk=pk)
        form = EmissionRequestForm(
            instance=emission_request,
            allow_valor=emission_request.allow_edit_valor_snapshot,
            allow_complemento=emission_request.allow_edit_complemento_snapshot,
        )
        return render(
            request,
            self.template_name,
            {"form": form, "emission_request": emission_request},
        )

    def post(self, request, pk):
        with transaction.atomic():
            emission_request = get_object_or_404(
                self._editable_queryset().select_for_update(), pk=pk
            )
            form = EmissionRequestForm(
                request.POST,
                instance=emission_request,
                allow_valor=emission_request.allow_edit_valor_snapshot,
                allow_complemento=emission_request.allow_edit_complemento_snapshot,
            )
            if not form.is_valid():
                return render(
                    request,
                    self.template_name,
                    {"form": form, "emission_request": emission_request},
                )
            try:
                services.update_and_resubmit(
                    emission_request,
                    request.user,
                    tomador=form.cleaned_data["tomador"],
                    competencia=form.cleaned_data["competencia"],
                    valor=form.cleaned_data.get("valor"),
                    complemento=form.cleaned_data.get("complemento", ""),
                )
            except (InvalidTransition, InactiveCompany) as exc:
                messages.error(request, str(exc))
                return redirect("client_request_detail", pk=pk)
        messages.success(request, "Solicitação corrigida e reenviada para revisão.")
        return redirect("client_request_detail", pk=pk)
