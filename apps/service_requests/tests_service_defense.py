"""Defesa em profundidade de create_and_submit/update_and_resubmit.

Chama os serviços diretamente (sem view) para provar que a rejeição de
preset/empresa inativos não depende do filtro das views.
"""
from django.test import TestCase

from apps.accounts.models import User
from apps.companies.models import Company
from apps.presets.models import Preset
from apps.service_requests import services
from apps.service_requests.domain import (
    InactiveCompany,
    InactivePreset,
    Status,
)
from apps.service_requests.models import EmissionRequest


class ServiceDefenseInDepthTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name="Empresa Ativa", cnpj="")
        self.preset = Preset.objects.create(
            company=self.company,
            name="Preset ativo",
            service_description="Descrição fictícia",
            allow_edit_valor=True,
        )
        self.client_user = User.objects.create_user(
            username="cliente.defesa",
            email="cliente.defesa@example.invalid",
            password="senha-segura-123",
            role=User.Role.CLIENT,
        )

    def test_create_and_submit_rejects_inactive_preset(self):
        self.preset.active = False
        self.preset.save(update_fields=["active"])

        with self.assertRaises(InactivePreset):
            services.create_and_submit(
                self.preset,
                self.client_user,
                tomador="Tomador",
                competencia="2026-07-01",
                valor="10.00",
            )
        self.assertEqual(EmissionRequest.objects.count(), 0)

    def test_create_and_submit_rejects_inactive_company(self):
        self.company.active = False
        self.company.save(update_fields=["active"])

        with self.assertRaises(InactiveCompany):
            services.create_and_submit(
                self.preset,
                self.client_user,
                tomador="Tomador",
                competencia="2026-07-01",
                valor="10.00",
            )
        self.assertEqual(EmissionRequest.objects.count(), 0)

    def test_update_and_resubmit_rejects_inactive_company(self):
        emission_request = services.create_and_submit(
            self.preset,
            self.client_user,
            tomador="Tomador",
            competencia="2026-07-01",
            valor="10.00",
        )
        services.return_for_fix(
            emission_request, self.client_user, "Motivo qualquer."
        )
        self.company.active = False
        self.company.save(update_fields=["active"])

        with self.assertRaises(InactiveCompany):
            services.update_and_resubmit(
                emission_request,
                self.client_user,
                tomador="Tomador corrigido",
                competencia="2026-07-01",
                valor="20.00",
            )
        emission_request.refresh_from_db()
        self.assertEqual(emission_request.status, Status.DEVOLVIDA)
        self.assertEqual(emission_request.tomador, "Tomador")

    def test_update_and_resubmit_allows_inactive_preset(self):
        emission_request = services.create_and_submit(
            self.preset,
            self.client_user,
            tomador="Tomador",
            competencia="2026-07-01",
            valor="10.00",
        )
        services.return_for_fix(
            emission_request, self.client_user, "Motivo qualquer."
        )
        self.preset.active = False
        self.preset.save(update_fields=["active"])

        updated = services.update_and_resubmit(
            emission_request,
            self.client_user,
            tomador="Tomador corrigido",
            competencia="2026-07-01",
            valor="20.00",
        )
        self.assertEqual(updated.status, Status.AGUARDANDO_REVISAO)
        self.assertEqual(updated.tomador, "Tomador corrigido")
