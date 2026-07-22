"""Testes do comando de bootstrap do ambiente local de demonstração.

Cobrem: guardas de ambiente, exclusividade e confirmação das flags, catálogo
(contas, papéis, perfis, empresas, presets, solicitações e histórico),
idempotência (inclusive da empresa inativa), detecção de cenário modificado,
senha determinística, limpeza seletiva de legados e o backup seguro do
``--reset-all``.

Isolamento: nenhum teste toca o ``BASE_DIR/db.sqlite3`` real. As operações
rodam no banco de teste efêmero do Django; o backup/caminho do ``--reset-all``
é exercitado por helpers que recebem o caminho por parâmetro, apontando para um
SQLite temporário.
"""
import os
import sqlite3
import tempfile
from decimal import Decimal
from io import StringIO
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from apps.accounts.models import User
from apps.companies.models import ClientProfile, Company
from apps.presets.models import Preset
from apps.service_requests.domain import Status
from apps.service_requests.management.commands import _demo_catalog as catalog
from apps.service_requests.management.commands.setup_demo import Command
from apps.service_requests.models import EmissionRequest


def run(*args):
    out, err = StringIO(), StringIO()
    call_command("setup_demo", *args, stdout=out, stderr=err)
    return out.getvalue(), err.getvalue()


@override_settings(DEBUG=True)
class SetupDemoSeedTests(TestCase):
    """Semeadura em ambiente local seguro (DEBUG=True, SQLite de teste)."""

    def test_command_creates_expected_accounts(self):
        run()
        for spec in catalog.USERS:
            self.assertTrue(
                User.objects.filter(username=spec["username"]).exists(),
                spec["username"],
            )

    def test_roles_staff_and_superuser(self):
        run()
        contador = User.objects.get(username="contador.demo")
        self.assertEqual(contador.role, User.Role.ACCOUNTANT)
        self.assertTrue(contador.is_staff)
        self.assertTrue(contador.is_superuser)

        assistente = User.objects.get(username="assistente.demo")
        self.assertEqual(assistente.role, User.Role.ACCOUNTANT)
        self.assertTrue(assistente.is_staff)
        self.assertFalse(assistente.is_superuser)

        cliente = User.objects.get(username="cliente.aurora")
        self.assertEqual(cliente.role, User.Role.CLIENT)
        self.assertFalse(cliente.is_staff)
        self.assertFalse(cliente.is_superuser)

    def test_client_profiles(self):
        run()
        self.assertEqual(
            ClientProfile.objects.get(user__username="cliente.aurora").company.name,
            catalog.COMPANY_AURORA,
        )
        self.assertEqual(
            ClientProfile.objects.get(user__username="cliente.horizonte").company.name,
            catalog.COMPANY_HORIZONTE,
        )
        self.assertFalse(
            ClientProfile.objects.filter(user__username="cliente.semempresa").exists()
        )

    def test_companies_active_and_inactive(self):
        run()
        self.assertTrue(Company.objects.get(name=catalog.COMPANY_AURORA).active)
        self.assertTrue(Company.objects.get(name=catalog.COMPANY_HORIZONTE).active)
        self.assertFalse(Company.objects.get(name=catalog.COMPANY_ESTACAO).active)

    def test_presets_active_and_inactive(self):
        run()
        self.assertEqual(Preset.objects.count(), len(catalog.PRESETS))
        antigo = Preset.objects.get(
            company__name=catalog.COMPANY_AURORA, name=catalog.PRESET_AURORA_ANTIGO
        )
        self.assertFalse(antigo.active)

    def test_request_state_distribution(self):
        run()
        self.assertEqual(EmissionRequest.objects.count(), 18)
        self.assertEqual(
            EmissionRequest.objects.filter(status=Status.AGUARDANDO_REVISAO).count(), 3
        )
        self.assertEqual(
            EmissionRequest.objects.filter(status=Status.DEVOLVIDA).count(), 5
        )
        self.assertEqual(
            EmissionRequest.objects.filter(status=Status.APROVADA).count(), 10
        )

    def test_client_pagination_and_small_queue(self):
        run()
        # Aurora tem 12 solicitações (lista do cliente pagina em 2 páginas).
        self.assertEqual(
            EmissionRequest.objects.filter(company__name=catalog.COMPANY_AURORA).count(),
            12,
        )
        # Fila do contador (AGUARDANDO_REVISAO) permanece enxuta.
        self.assertEqual(
            EmissionRequest.objects.filter(status=Status.AGUARDANDO_REVISAO).count(), 3
        )

    def test_event_sequences_and_actors(self):
        run()
        fixed = EmissionRequest.objects.get(tomador__endswith="#11")  # aprovada após correção
        actions = list(
            fixed.events.order_by("created_at", "id").values_list("action", flat=True)
        )
        self.assertEqual(actions, ["SUBMITTED", "RETURNED", "SUBMITTED", "APPROVED"])
        self.assertEqual(
            fixed.events.filter(action="APPROVED").first().actor.username,
            "contador.demo",
        )
        self.assertEqual(
            fixed.events.filter(action="SUBMITTED").first().actor.username,
            "cliente.aurora",
        )
        # review_note limpo após reenvio; motivo preservado no evento RETURNED.
        self.assertEqual(fixed.review_note, "")
        self.assertEqual(
            fixed.events.filter(action="RETURNED").first().note, catalog.MOTIVO_VALOR
        )

    def test_returned_request_keeps_review_note(self):
        run()
        returned = EmissionRequest.objects.get(tomador__endswith="#03")
        self.assertEqual(returned.status, Status.DEVOLVIDA)
        self.assertEqual(returned.review_note, catalog.MOTIVO_PERIODO)

    def test_snapshots_coherent(self):
        run()
        locked = EmissionRequest.objects.filter(
            company__name=catalog.COMPANY_AURORA,
            preset_name=catalog.PRESET_AURORA_CONSULTORIA,
        ).first()
        self.assertFalse(locked.allow_edit_valor_snapshot)
        self.assertTrue(locked.allow_edit_complemento_snapshot)
        self.assertEqual(locked.valor, Decimal("2500.00"))

    def test_company_fk_stable_and_estacao_history_visible(self):
        run()
        estacao = Company.objects.get(name=catalog.COMPANY_ESTACAO)
        historicas = EmissionRequest.objects.filter(company=estacao)
        self.assertEqual(historicas.count(), 2)
        self.assertFalse(estacao.active)

    def test_idempotent_second_run_no_duplicates(self):
        run()
        counts = (
            User.objects.count(),
            Company.objects.count(),
            Preset.objects.count(),
            EmissionRequest.objects.count(),
        )
        run()
        self.assertEqual(
            counts,
            (
                User.objects.count(),
                Company.objects.count(),
                Preset.objects.count(),
                EmissionRequest.objects.count(),
            ),
        )

    def test_deleting_one_request_recreates_only_it(self):
        run()
        total = EmissionRequest.objects.count()
        target = EmissionRequest.objects.get(tomador__endswith="#06")
        target.events.all().delete()
        target.delete()
        self.assertEqual(EmissionRequest.objects.count(), total - 1)
        run()
        self.assertEqual(EmissionRequest.objects.count(), total)
        self.assertTrue(EmissionRequest.objects.filter(tomador__endswith="#06").exists())

    def test_estacao_scenario_recreated_and_stays_inactive(self):
        run()
        estacao = Company.objects.get(name=catalog.COMPANY_ESTACAO)
        target = EmissionRequest.objects.get(tomador__endswith="#17")
        target.events.all().delete()
        target.delete()
        run()
        self.assertTrue(EmissionRequest.objects.filter(tomador__endswith="#17").exists())
        estacao.refresh_from_db()
        self.assertFalse(estacao.active)

    def test_modified_scenario_reported_not_reverted(self):
        run()
        modified = EmissionRequest.objects.get(tomador__endswith="#08")  # era APROVADA
        modified.status = Status.DEVOLVIDA
        modified.review_note = "mexido manualmente"
        modified.save(update_fields=["status", "review_note"])
        out, _ = run()
        self.assertIn("MODIFICADA", out.upper())
        modified.refresh_from_db()
        # Não revertida: permanece como foi deixada pelo uso manual.
        self.assertEqual(modified.status, Status.DEVOLVIDA)
        self.assertEqual(modified.review_note, "mexido manualmente")

    def test_password_default_and_reset_each_run(self):
        run()
        user = User.objects.get(username="cliente.aurora")
        self.assertTrue(user.check_password(catalog.DEFAULT_DEMO_PASSWORD))
        run("--password", "outra-senha-demo-2026")
        user.refresh_from_db()
        self.assertTrue(user.check_password("outra-senha-demo-2026"))

    @mock.patch.dict(os.environ, {catalog.DEMO_PASSWORD_ENV: "env-senha-demo-42"})
    def test_password_from_env(self):
        run()
        user = User.objects.get(username="cliente.aurora")
        self.assertTrue(user.check_password("env-senha-demo-42"))

    def test_reset_removes_legacy_and_preserves_non_demo(self):
        # legados conhecidos
        User.objects.create_user(
            username="cliente.fable",
            email="cliente.fable@example.invalid",
            password="x",
            role=User.Role.CLIENT,
        )
        Company.objects.create(name="Empresa Chrome", active=True)
        # dado NÃO-demo que deve ser preservado
        User.objects.create_superuser(
            username="chefe.real", email="chefe.real@example.invalid", password="x"
        )
        run("--reset", "--yes")
        self.assertFalse(User.objects.filter(username="cliente.fable").exists())
        self.assertFalse(Company.objects.filter(name="Empresa Chrome").exists())
        self.assertTrue(User.objects.filter(username="chefe.real").exists())

    def test_reset_prints_found_records_before_deleting(self):
        User.objects.create_user(
            username="cliente.fable",
            email="cliente.fable@example.invalid",
            password="x",
            role=User.Role.CLIENT,
        )
        out, _ = run("--reset", "--yes")
        self.assertIn("cliente.fable", out)

    def test_yes_without_reset_warns_and_seeds(self):
        out, _ = run("--yes")
        self.assertIn("efeito", out)
        self.assertEqual(EmissionRequest.objects.count(), 18)

    def test_summary_prints_password_and_fiscal_warning(self):
        out, _ = run()
        self.assertIn(catalog.DEFAULT_DEMO_PASSWORD, out)
        self.assertIn("DOCUMENTO SEM VALOR FISCAL", out)
        self.assertIn("Nao reutilize esta senha", out)


class SetupDemoGuardTests(TestCase):
    """Guardas de ambiente e regras das flags."""

    @override_settings(DEBUG=False)
    def test_refuses_when_debug_false(self):
        with self.assertRaises(CommandError):
            run()

    @override_settings(DEBUG=True)
    def test_refuses_when_not_sqlite(self):
        with mock.patch(
            "apps.service_requests.management.commands.setup_demo.connection"
        ) as fake:
            fake.vendor = "postgresql"
            with self.assertRaises(CommandError):
                run()

    @override_settings(DEBUG=True)
    def test_reset_and_reset_all_mutually_exclusive(self):
        with self.assertRaises(CommandError):
            run("--reset", "--reset-all", "--yes")

    @override_settings(DEBUG=True)
    def test_reset_requires_yes(self):
        with self.assertRaises(CommandError):
            run("--reset")
        self.assertEqual(User.objects.count(), 0)

    @override_settings(DEBUG=True)
    def test_reset_all_requires_yes(self):
        with self.assertRaises(CommandError):
            run("--reset-all")


class SetupDemoResetAllHelpersTests(TestCase):
    """Backup seguro e guard de caminho do --reset-all, isolados do banco real."""

    def test_exact_db_path_guard_rejects_other_path(self):
        command = Command()
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(CommandError):
                command._require_exact_db_path(Path(tmp) / "outro.sqlite3")

    def test_exact_db_path_guard_accepts_default(self):
        command = Command()
        # Não deve levantar para o caminho padrão do projeto.
        command._require_exact_db_path(Path(settings.BASE_DIR) / "db.sqlite3")

    def test_backup_creates_nonempty_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "db.sqlite3"
            conn = sqlite3.connect(str(db_path))
            conn.execute("CREATE TABLE t (x INTEGER)")
            conn.execute("INSERT INTO t VALUES (1)")
            conn.commit()
            conn.close()

            backup_path = Command().backup_sqlite(db_path)
            self.assertTrue(backup_path.exists())
            self.assertGreater(backup_path.stat().st_size, 0)

    def test_backup_aborts_when_source_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(CommandError):
                Command().backup_sqlite(Path(tmp) / "inexistente.sqlite3")
