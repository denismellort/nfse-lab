"""Teste dedicado da migração service_requests.0002.

Migra o banco de teste de volta para o estado da 0001 (schema antigo, sem
``company`` nem snapshot), cria uma ``EmissionRequest`` naquele schema a
partir de um preset real, reaplica a 0002 e confirma o backfill e o estado
final obrigatório sem default permanente. Usa ``TransactionTestCase`` porque
alterações de schema não podem ficar dentro da transação envolvente de
``TestCase``. Termina sempre com o schema aplicado até a migração mais
recente, restaurando o estado atual das migrações para o resto da suíte.
"""
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

from apps.service_requests.models import EmissionRequest as CurrentEmissionRequest


class Migration0002BackfillTests(TransactionTestCase):
    migrate_from = [("service_requests", "0001_initial")]
    migrate_to = [("service_requests", "0002_company_and_preset_snapshot")]

    def setUp(self):
        executor = MigrationExecutor(connection)
        executor.migrate(self.migrate_from)

        old_apps = executor.loader.project_state(self.migrate_from).apps
        OldCompany = old_apps.get_model("companies", "Company")
        OldUser = old_apps.get_model("accounts", "User")
        OldPreset = old_apps.get_model("presets", "Preset")
        OldEmissionRequest = old_apps.get_model("service_requests", "EmissionRequest")

        company = OldCompany.objects.create(
            name="Empresa Schema Antigo", cnpj="", active=True
        )
        user = OldUser.objects.create(username="cliente.migracao", role="CLIENT")
        preset = OldPreset.objects.create(
            company=company,
            name="Preset schema antigo",
            service_description="Descrição no schema antigo",
            allow_edit_valor=False,
            allow_edit_complemento=True,
            default_valor="321.00",
            active=True,
        )
        old_request = OldEmissionRequest.objects.create(
            preset=preset,
            created_by=user,
            tomador="Tomador schema antigo",
            valor="321.00",
            competencia="2026-01-01",
            status="RASCUNHO",
        )

        self.company_pk = company.pk
        self.preset_pk = preset.pk
        self.preset_name = preset.name
        self.preset_service_description = preset.service_description
        self.preset_allow_edit_valor = preset.allow_edit_valor
        self.preset_allow_edit_complemento = preset.allow_edit_complemento
        self.old_request_pk = old_request.pk

        # Reaplica a migração alvo (nova instância: o loader anterior ficou
        # obsoleto após a migração para trás).
        MigrationExecutor(connection).migrate(self.migrate_to)

    def tearDown(self):
        # Garante que o schema termine na migração mais recente conhecida,
        # não apenas na 0002, para não deixar a suíte num estado antigo.
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        targets = executor.loader.graph.leaf_nodes("service_requests")
        executor.migrate(targets)

    def test_backfill_populates_company_and_snapshot_from_preset(self):
        request = CurrentEmissionRequest.objects.get(pk=self.old_request_pk)

        self.assertEqual(request.company_id, self.company_pk)
        self.assertEqual(request.preset_name, self.preset_name)
        self.assertEqual(request.service_description, self.preset_service_description)
        self.assertEqual(
            request.allow_edit_valor_snapshot, self.preset_allow_edit_valor
        )
        self.assertEqual(
            request.allow_edit_complemento_snapshot,
            self.preset_allow_edit_complemento,
        )

    def test_final_state_fields_are_required_without_permanent_default(self):
        for field_name in (
            "company",
            "preset_name",
            "service_description",
            "allow_edit_valor_snapshot",
            "allow_edit_complemento_snapshot",
        ):
            field = CurrentEmissionRequest._meta.get_field(field_name)
            self.assertFalse(field.null, f"{field_name} deveria ser obrigatório")
            self.assertFalse(
                field.has_default(), f"{field_name} não deveria ter default"
            )
