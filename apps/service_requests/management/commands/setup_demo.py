"""Comando de bootstrap do ambiente **local** de demonstração.

Cria um catálogo determinístico e humanamente compreensível (empresas,
usuários, presets e solicitações em vários estados) para que uma pessoa possa
explorar o MVP sem depender de um agente. Toda a lógica de dados vive aqui; o
``_demo_catalog`` é só dados. Nenhuma integração fiscal é tocada.

Modos:

- ``setup_demo``                 idempotente, NÃO destrutivo;
- ``setup_demo --reset --yes``   remove os dados demo + resíduos legados
                                 conhecidos (por igualdade exata) e reconstrói;
- ``setup_demo --reset-all --yes`` limpeza total local (com backup seguro do
                                 SQLite) e reconstrução.

Guardas de segurança: só roda com ``DEBUG=True`` e banco **SQLite**;
``--reset-all`` ainda exige que o banco seja exatamente ``BASE_DIR/db.sqlite3``.
As senhas nunca são gravadas em texto puro (hash via ``set_password``).
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from apps.accounts.models import User
from apps.companies.models import ClientProfile, Company
from apps.presets.models import Preset
from apps.service_requests import services
from apps.service_requests.domain import Status
from apps.service_requests.models import EmissionRequest, ReviewEvent

from . import _demo_catalog as catalog

# Estado final e sequência de eventos esperada por cenário (para a detecção
# "modificada pelo uso manual").
_FINAL_STATUS = {
    catalog.FINAL_WAITING: Status.AGUARDANDO_REVISAO,
    catalog.FINAL_RETURNED: Status.DEVOLVIDA,
    catalog.FINAL_APPROVED: Status.APROVADA,
    catalog.FINAL_APPROVED_AFTER_FIX: Status.APROVADA,
}
_FINAL_EVENTS = {
    catalog.FINAL_WAITING: ["SUBMITTED"],
    catalog.FINAL_RETURNED: ["SUBMITTED", "RETURNED"],
    catalog.FINAL_APPROVED: ["SUBMITTED", "APPROVED"],
    catalog.FINAL_APPROVED_AFTER_FIX: ["SUBMITTED", "RETURNED", "SUBMITTED", "APPROVED"],
}


class Command(BaseCommand):
    help = "Cria/atualiza o ambiente local de demonstração (dados fictícios)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Remove dados demo + legados conhecidos e reconstrói (exige --yes).",
        )
        parser.add_argument(
            "--reset-all",
            action="store_true",
            help="Limpeza total local com backup e reconstrói (exige --yes).",
        )
        parser.add_argument(
            "--yes",
            action="store_true",
            help="Confirma uma operação destrutiva (--reset ou --reset-all).",
        )
        parser.add_argument(
            "--password",
            default=None,
            help="Senha das contas demo (tem prioridade sobre a env e o default).",
        )

    # -- orquestração -------------------------------------------------------
    def handle(self, *args, **options):
        reset = options["reset"]
        reset_all = options["reset_all"]
        yes = options["yes"]

        if reset and reset_all:
            raise CommandError("--reset e --reset-all são mutuamente exclusivos.")

        destructive = reset or reset_all
        if destructive and not yes:
            flag = "--reset-all" if reset_all else "--reset"
            raise CommandError(
                f"{flag} é destrutivo e exige confirmação explícita: adicione --yes."
            )
        if yes and not destructive:
            self.stdout.write(
                self.style.WARNING(
                    "--yes não tem efeito sem --reset/--reset-all; seguindo em "
                    "modo idempotente não destrutivo."
                )
            )

        # Seedar dados demo com senha conhecida é uma operação de desenvolvimento:
        # exige ambiente local seguro em qualquer modo.
        self._require_safe_env()

        password, password_source = self._resolve_password(options["password"])
        db_path = self._db_path()
        self.stdout.write(
            f"Banco: {db_path}  (SQLite, DEBUG={settings.DEBUG})"
        )

        if reset_all:
            self._run_reset_all(db_path, password)
        elif reset:
            with transaction.atomic():
                self._reset_selective()
                report = self._build_catalog(password)
            self._print_summary(report, password, password_source)
            return
        else:
            with transaction.atomic():
                report = self._build_catalog(password)
            self._print_summary(report, password, password_source)
            return

        # reset_all já reconstruiu; imprimir resumo.
        self._print_summary(self._last_report, password, password_source)

    # -- guardas de segurança ----------------------------------------------
    def _require_safe_env(self):
        if not settings.DEBUG:
            raise CommandError(
                "setup_demo só roda com DEBUG=True (ambiente local). Abortado."
            )
        if connection.vendor != "sqlite":
            raise CommandError(
                "setup_demo só roda com banco SQLite local "
                f"(vendor atual: {connection.vendor}). Abortado."
            )

    def _db_path(self) -> Path:
        return Path(connection.settings_dict["NAME"])

    def _require_exact_db_path(self, db_path: Path):
        expected = (Path(settings.BASE_DIR) / "db.sqlite3").resolve()
        if Path(db_path).resolve() != expected:
            raise CommandError(
                "--reset-all só opera no banco local padrão "
                f"({expected}); caminho atual: {Path(db_path).resolve()}. Abortado."
            )

    # -- limpeza total (--reset-all) ---------------------------------------
    def _run_reset_all(self, db_path: Path, password: str):
        self._require_exact_db_path(db_path)
        backup_path = self.backup_sqlite(db_path)
        self.stdout.write(self.style.WARNING(f"Backup criado: {backup_path}"))
        try:
            call_command("flush", "--no-input", verbosity=0)
            with transaction.atomic():
                self._last_report = self._build_catalog(password)
        except Exception:
            self.stderr.write(
                self.style.ERROR(
                    "Falha durante --reset-all. O backup foi PRESERVADO.\n"
                    "Para restaurar: pare o servidor e copie o backup de volta:\n"
                    f'  copy "{backup_path}" "{Path(db_path)}"'
                )
            )
            raise

    def backup_sqlite(self, db_path) -> Path:
        """Cria um backup seguro do SQLite usando a API ``sqlite3.backup``.

        Recebe o caminho por parâmetro (injetável) para permitir testes com um
        banco temporário — nunca depende do banco real. Confirma existência e
        tamanho > 0 antes de retornar; caso contrário levanta ``CommandError``.
        """
        db_path = Path(db_path)
        if not db_path.exists():
            raise CommandError(f"Banco não encontrado para backup: {db_path}")

        backup_path = self._next_backup_path(db_path)
        source = sqlite3.connect(str(db_path))
        try:
            dest = sqlite3.connect(str(backup_path))
            try:
                source.backup(dest)
            finally:
                dest.close()
        finally:
            source.close()

        if not backup_path.exists() or backup_path.stat().st_size == 0:
            raise CommandError(f"Backup falhou ou ficou vazio: {backup_path}")
        return backup_path

    @staticmethod
    def _next_backup_path(db_path: Path) -> Path:
        n = 1
        while True:
            candidate = db_path.with_name(f"{db_path.name}.bak-{n}")
            if not candidate.exists():
                return candidate
            n += 1

    # -- limpeza seletiva (--reset) ----------------------------------------
    def _reset_selective(self):
        demo_usernames = {u["username"] for u in catalog.USERS}
        demo_company_names = {c["name"] for c in catalog.COMPANIES}
        usernames = demo_usernames | set(catalog.LEGACY_USERNAMES)
        company_names = demo_company_names | set(catalog.LEGACY_COMPANY_NAMES)

        users_qs = User.objects.filter(username__in=usernames)
        companies_qs = Company.objects.filter(name__in=company_names)

        found_users = sorted(users_qs.values_list("username", flat=True))
        found_companies = sorted(companies_qs.values_list("name", flat=True))
        req_count = EmissionRequest.objects.filter(company__in=companies_qs).count()

        self.stdout.write("Reset seletivo — registros encontrados (serão removidos):")
        self.stdout.write("  usuarios: " + (", ".join(found_users) or "(nenhum)"))
        self.stdout.write("  empresas: " + (", ".join(found_companies) or "(nenhum)"))
        self.stdout.write(f"  solicitacoes: {req_count}")

        # Ordem por dependência (FKs PROTECT): eventos/solicitações → perfis →
        # presets → empresas → usuários. ReviewEvent cascateia de EmissionRequest.
        EmissionRequest.objects.filter(company__in=companies_qs).delete()
        ClientProfile.objects.filter(user__in=users_qs).delete()
        ClientProfile.objects.filter(company__in=companies_qs).delete()
        Preset.objects.filter(company__in=companies_qs).delete()
        companies_qs.delete()
        users_qs.delete()

    # -- construção do catálogo --------------------------------------------
    def _build_catalog(self, password: str) -> dict:
        report = {
            "companies": [],
            "users": [],
            "presets": 0,
            "requests_created": 0,
            "requests_existing": 0,
            "requests_modified": [],
        }

        # 1) Empresas — garantidas ATIVAS durante a semeadura (solicitações
        #    exigem empresa ativa). As inativas são desativadas ao final.
        company_objs = {}
        inactive_names = set()
        for c in catalog.COMPANIES:
            obj, created = Company.objects.get_or_create(
                name=c["name"], defaults={"cnpj": c["cnpj"], "active": True}
            )
            changed_fields = []
            if obj.cnpj != c["cnpj"]:
                obj.cnpj = c["cnpj"]
                changed_fields.append("cnpj")
            if not obj.active:  # reativa temporariamente para semear
                obj.active = True
                changed_fields.append("active")
            if changed_fields:
                obj.save(update_fields=changed_fields)
            company_objs[c["name"]] = obj
            if not c["active"]:
                inactive_names.add(c["name"])
            report["companies"].append((c["name"], "criada" if created else "existente"))

        # 2) Presets (determinísticos: update_or_create).
        preset_objs = {}
        for p in catalog.PRESETS:
            obj, _ = Preset.objects.update_or_create(
                company=company_objs[p["company"]],
                name=p["name"],
                defaults={
                    "service_description": p["service_description"],
                    "default_valor": p["default_valor"],
                    "allow_edit_valor": p["allow_edit_valor"],
                    "allow_edit_complemento": p["allow_edit_complemento"],
                    "active": p["active"],
                },
            )
            preset_objs[(p["company"], p["name"])] = obj
            report["presets"] += 1

        # 3) Usuários (senha determinística em toda execução).
        user_objs = {}
        for u in catalog.USERS:
            obj, created = self._ensure_user(u, password)
            user_objs[u["username"]] = obj
            report["users"].append((u["username"], "criado" if created else "atualizado"))

        # 4) Perfis de cliente.
        for u in catalog.USERS:
            if u["company"]:
                ClientProfile.objects.get_or_create(
                    user=user_objs[u["username"]],
                    defaults={"company": company_objs[u["company"]]},
                )

        # 5) Solicitações (empresas ainda ativas).
        try:
            for r in catalog.REQUESTS:
                self._ensure_request(r, company_objs, preset_objs, user_objs, report)
        finally:
            # 6) Desativa as empresas inativas — mesmo se a etapa 5 falhar, para
            #    manter a invariante do catálogo (a transação externa reverte
            #    tudo em caso de erro, então o estado final é sempre coerente).
            for name in inactive_names:
                obj = company_objs[name]
                if obj.active:
                    obj.active = False
                    obj.save(update_fields=["active"])

        return report

    def _ensure_user(self, spec: dict, password: str):
        username = spec["username"]
        try:
            user = User.objects.get(username=username)
            created = False
        except User.DoesNotExist:
            user = User(username=username)
            created = True

        if spec["kind"] == "superuser":
            user.role = User.Role.ACCOUNTANT
            user.is_staff = True
            user.is_superuser = True
        elif spec["kind"] == "accountant_plain":
            user.role = User.Role.ACCOUNTANT
            user.is_staff = True
            user.is_superuser = False
        else:  # client
            user.role = User.Role.CLIENT
            user.is_staff = False
            user.is_superuser = False

        user.email = f"{username}@example.invalid"
        user.is_active = True
        user.set_password(password)  # hash; senha redefinida deterministicamente
        user.save()
        return user, created

    def _ensure_request(self, r, company_objs, preset_objs, user_objs, report):
        company = company_objs[r["company"]]
        preset = preset_objs[(r["company"], r["preset"])]
        tomador = r["tomador"]
        competencia = r["competencia"]

        existing = (
            EmissionRequest.objects.filter(
                company=company,
                preset=preset,
                tomador=tomador,
                competencia=competencia,
            )
            .order_by("id")
            .first()
        )
        if existing is not None:
            if self._scenario_matches(existing, r):
                report["requests_existing"] += 1
            else:
                report["requests_modified"].append(tomador)
            return

        client = user_objs[catalog.CLIENT_BY_COMPANY[r["company"]]]
        accountant = user_objs[catalog.ACCOUNTANT_USERNAME]
        self._drive_scenario(r, preset, client, accountant)
        report["requests_created"] += 1

    def _drive_scenario(self, r, preset, client, accountant):
        emission = services.create_and_submit(
            preset,
            client,
            tomador=r["tomador"],
            competencia=r["competencia"],
            valor=r.get("valor"),
            complemento=r.get("complemento", ""),
        )
        final = r["final"]
        if final == catalog.FINAL_WAITING:
            return emission
        if final == catalog.FINAL_RETURNED:
            services.return_for_fix(emission, accountant, r["motivo"])
            return emission
        if final == catalog.FINAL_APPROVED:
            services.approve(emission, accountant)
            return emission
        if final == catalog.FINAL_APPROVED_AFTER_FIX:
            services.return_for_fix(emission, accountant, r["motivo"])
            services.update_and_resubmit(
                emission,
                client,
                tomador=r["tomador"],
                competencia=r["competencia"],
                valor=r.get("valor_corrigido"),
                complemento=r.get("complemento", ""),
            )
            services.approve(emission, accountant)
            return emission
        raise CommandError(f"Estado final desconhecido no catálogo: {final}")

    def _scenario_matches(self, emission, r) -> bool:
        """Compara o estado atual com o alvo do roteiro (não só o status)."""
        final = r["final"]
        if emission.status != _FINAL_STATUS[final]:
            return False

        actual_events = list(
            emission.events.order_by("created_at", "id").values_list("action", flat=True)
        )
        if actual_events != _FINAL_EVENTS[final]:
            return False

        expected_note = r["motivo"] if final == catalog.FINAL_RETURNED else ""
        if emission.review_note != expected_note:
            return False

        if emission.preset_name != r["preset"]:
            return False

        preset_spec = self._preset_spec(r["company"], r["preset"])
        if emission.allow_edit_valor_snapshot != preset_spec["allow_edit_valor"]:
            return False
        if emission.allow_edit_complemento_snapshot != preset_spec["allow_edit_complemento"]:
            return False

        if emission.valor != self._expected_valor(r, preset_spec):
            return False

        return True

    @staticmethod
    def _preset_spec(company_name, preset_name):
        for p in catalog.PRESETS:
            if p["company"] == company_name and p["name"] == preset_name:
                return p
        raise CommandError(f"Preset ausente no catálogo: {preset_name}")

    @staticmethod
    def _expected_valor(r, preset_spec):
        if r["final"] == catalog.FINAL_APPROVED_AFTER_FIX:
            return r["valor_corrigido"]
        if preset_spec["allow_edit_valor"]:
            return r.get("valor")
        return preset_spec["default_valor"]

    # -- senha e resumo -----------------------------------------------------
    def _resolve_password(self, cli_password):
        if cli_password:
            return cli_password, "--password"
        env_value = os.environ.get(catalog.DEMO_PASSWORD_ENV)
        if env_value:
            return env_value, f"env {catalog.DEMO_PASSWORD_ENV}"
        return catalog.DEFAULT_DEMO_PASSWORD, "default"

    def _print_summary(self, report, password, password_source):
        write = self.stdout.write
        for name in report.get("requests_modified", []):
            write(
                self.style.WARNING(
                    f'Solicitação "{name}" foi MODIFICADA pelo uso manual — '
                    "não foi revertida. Execute `setup_demo --reset --yes` "
                    "para restaurar o estado inicial."
                )
            )

        write("")
        write(self.style.SUCCESS("CONTAS DE DEMONSTRACAO (ambiente LOCAL e FICTICIO)"))
        labels = {
            "contador.demo": "ACCOUNTANT superuser   -> Admin + Fila de revisao",
            "assistente.demo": "ACCOUNTANT (sem backoffice, 403 controlado)",
            "cliente.aurora": "CLIENT  @ Aurora",
            "cliente.horizonte": "CLIENT  @ Horizonte",
            "cliente.estacao": "CLIENT  @ Estacao (inativa)",
            "cliente.semempresa": "CLIENT  sem empresa",
        }
        for username, label in labels.items():
            write(f"  {username:<20} {label}")

        write(
            f"  Senha (todos): {password}   (origem: {password_source})"
        )
        write(
            self.style.WARNING(
                "  >> Somente ambiente local de demonstracao. "
                "Nao reutilize esta senha. <<"
            )
        )
        write("")
        write(
            "URLs:  Login http://127.0.0.1:8000/login/   Cliente /cliente/   "
            "Fila /revisao/   Admin /admin/"
        )
        write(
            f"Resumo: {report['presets']} presets, "
            f"{report['requests_created']} solicitacoes criadas, "
            f"{report['requests_existing']} ja existentes, "
            f"{len(report['requests_modified'])} modificadas pelo uso manual."
        )
        write(
            self.style.WARNING(
                "Aviso: DOCUMENTO SEM VALOR FISCAL — nenhuma integracao fiscal."
            )
        )
