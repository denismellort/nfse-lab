"""Testes de validação do Preset."""
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.companies.models import Company
from apps.presets.models import Preset


class PresetValidationTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(
            name="Empresa Exemplo", cnpj="00.000.000/0000-00"
        )

    def test_default_valor_required_when_client_cannot_edit_valor(self):
        preset = Preset(
            company=self.company,
            name="Serviço fixo",
            service_description="Descrição fictícia",
            allow_edit_valor=False,
            default_valor=None,
        )
        with self.assertRaises(ValidationError):
            preset.full_clean()

    def test_default_valor_optional_when_client_can_edit_valor(self):
        preset = Preset(
            company=self.company,
            name="Serviço variável",
            service_description="Descrição fictícia",
            allow_edit_valor=True,
            default_valor=None,
        )
        preset.full_clean()  # não deve levantar

    def test_valid_when_default_valor_provided_and_not_editable(self):
        preset = Preset(
            company=self.company,
            name="Serviço fixo",
            service_description="Descrição fictícia",
            allow_edit_valor=False,
            default_valor="150.00",
        )
        preset.full_clean()  # não deve levantar
