# Migração manual (não gerada por makemigrations): endurece EmissionRequest
# com uma FK própria e estável para Company e um snapshot completo do preset
# no momento da criação, em três passos no mesmo arquivo — sem default
# permanente no modelo ao final.

import django.db.models.deletion
from django.db import migrations, models


def backfill_company_and_preset_snapshot(apps, schema_editor):
    """Preenche os cinco campos novos a partir do preset de cada linha existente."""
    EmissionRequest = apps.get_model("service_requests", "EmissionRequest")
    for request in EmissionRequest.objects.select_related("preset").all():
        preset = request.preset
        request.company_id = preset.company_id
        request.preset_name = preset.name
        request.service_description = preset.service_description
        request.allow_edit_valor_snapshot = preset.allow_edit_valor
        request.allow_edit_complemento_snapshot = preset.allow_edit_complemento
        request.save(
            update_fields=[
                "company",
                "preset_name",
                "service_description",
                "allow_edit_valor_snapshot",
                "allow_edit_complemento_snapshot",
            ]
        )


def noop_reverse(apps, schema_editor):
    """Reverso intencionalmente vazio: os campos são removidos pelo AlterField/
    RemoveField reverso desta mesma migração, não há dado a desfazer aqui."""


class Migration(migrations.Migration):

    dependencies = [
        ("companies", "0001_initial"),
        ("service_requests", "0001_initial"),
    ]

    operations = [
        # 1) Campos novos temporariamente opcionais, para permitir o backfill.
        migrations.AddField(
            model_name="emissionrequest",
            name="company",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="emission_requests",
                to="companies.company",
            ),
        ),
        migrations.AddField(
            model_name="emissionrequest",
            name="preset_name",
            field=models.CharField(
                max_length=200, null=True, verbose_name="nome do preset"
            ),
        ),
        migrations.AddField(
            model_name="emissionrequest",
            name="service_description",
            field=models.TextField(null=True, verbose_name="descrição do serviço"),
        ),
        migrations.AddField(
            model_name="emissionrequest",
            name="allow_edit_valor_snapshot",
            field=models.BooleanField(null=True, verbose_name="permitia editar valor"),
        ),
        migrations.AddField(
            model_name="emissionrequest",
            name="allow_edit_complemento_snapshot",
            field=models.BooleanField(
                null=True, verbose_name="permitia editar complemento"
            ),
        ),
        # 2) Backfill a partir do preset de cada solicitação existente.
        migrations.RunPython(
            backfill_company_and_preset_snapshot, noop_reverse
        ),
        # 3) Estado final: obrigatórios, sem default no modelo.
        migrations.AlterField(
            model_name="emissionrequest",
            name="company",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="emission_requests",
                to="companies.company",
            ),
        ),
        migrations.AlterField(
            model_name="emissionrequest",
            name="preset_name",
            field=models.CharField(max_length=200, verbose_name="nome do preset"),
        ),
        migrations.AlterField(
            model_name="emissionrequest",
            name="service_description",
            field=models.TextField(verbose_name="descrição do serviço"),
        ),
        migrations.AlterField(
            model_name="emissionrequest",
            name="allow_edit_valor_snapshot",
            field=models.BooleanField(verbose_name="permitia editar valor"),
        ),
        migrations.AlterField(
            model_name="emissionrequest",
            name="allow_edit_complemento_snapshot",
            field=models.BooleanField(verbose_name="permitia editar complemento"),
        ),
    ]
