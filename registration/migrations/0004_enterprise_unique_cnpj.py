import re

from django.db import migrations, models


def normalize_cnpj(apps, schema_editor):
    """Guarda apenas os dígitos do CNPJ (e NULL quando vazio) antes de exigir unicidade."""
    Enterprise = apps.get_model("registration", "Enterprise")
    for enterprise in Enterprise.objects.exclude(cnpj__isnull=True):
        digits = re.sub(r"\D", "", enterprise.cnpj) or None
        if digits != enterprise.cnpj:
            enterprise.cnpj = digits
            enterprise.save(update_fields=["cnpj"])


class Migration(migrations.Migration):
    dependencies = [
        ("registration", "0003_employee_base_salary_employee_cpf_employee_role_and_more"),
    ]

    operations = [
        migrations.RunPython(normalize_cnpj, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="enterprise",
            constraint=models.UniqueConstraint(
                condition=models.Q(("cnpj__isnull", False)),
                fields=("cnpj",),
                name="unique_enterprise_cnpj",
            ),
        ),
    ]
