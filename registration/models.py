from django.db import models

from core.models import BaseModel


class Enterprise(BaseModel):
    name = models.CharField(
        db_column="name",
        max_length=256,
        null=False,
    )
    legal_name = models.CharField(
        db_column="legal_name", max_length=256, null=True, blank=True, verbose_name="Razão Social"
    )
    cnpj = models.CharField(db_column="cnpj", max_length=18, null=True, blank=True, verbose_name="CNPJ")

    class Meta:
        managed = True
        db_table = "enterprises"
        constraints = [
            models.UniqueConstraint(
                fields=["cnpj"],
                condition=models.Q(cnpj__isnull=False),
                name="unique_enterprise_cnpj",
            ),
        ]


class Employee(BaseModel):
    active = models.BooleanField(db_column="active", default=True)
    enrollment = models.CharField(
        db_column="registration",
        null=True,
        max_length=256,
    )
    cpf = models.CharField(db_column="cpf", max_length=14, null=True, blank=True, verbose_name="CPF")
    role = models.CharField(db_column="role", max_length=150, null=True, blank=True, verbose_name="Cargo")
    base_salary = models.DecimalField(
        db_column="base_salary", max_digits=10, decimal_places=2, default=0.00, verbose_name="Salário Base"
    )
    transport_voucher = models.BooleanField(
        db_column="transport_voucher", default=False, verbose_name="Optante Vale Transporte"
    )
    transport_voucher_daily_rate = models.DecimalField(
        db_column="transport_voucher_daily_rate",
        max_digits=8,
        decimal_places=2,
        default=0.00,
        verbose_name="Valor Diário VT",
    )
    transport_voucher_discount_percentage = models.DecimalField(
        db_column="transport_voucher_discount_percentage",
        max_digits=5,
        decimal_places=2,
        default=6.00,
        verbose_name="Taxa de Desconto VT (%)",
    )
    user = models.ForeignKey(
        "core.User",
        on_delete=models.CASCADE,
        db_column="user_id",
        null=False,
    )
    enterprise = models.ForeignKey(
        "registration.Enterprise",
        on_delete=models.CASCADE,
        db_column="enterprise_id",
        null=False,
    )
    registry = models.ManyToManyField(
        to="Beat",
        through="EmployeeBeat",
    )

    class Meta:
        managed = True
        db_table = "employees"


class Beat(BaseModel):
    class TYPE(models.TextChoices):
        ENTRY = (
            "en",
            "Entrada",
        )
        EXIT = (
            "ex",
            "Saída",
        )
        LUNCH = (
            "lu",
            "Saída para almoço",
        )
        RETURN_LUCH = (
            "rl",
            "Retorno do almoço",
        )

    type = models.CharField(
        db_column="type",
        choices=TYPE.choices,
        null=False,
        max_length=2,
    )
    registry = models.ManyToManyField(
        to="Employee",
        through="EmployeeBeat",
    )

    class Meta:
        managed = True
        db_table = "beats"


class EmployeeBeat(BaseModel):
    date = models.DateField(
        db_column="date",
        null=False,
    )
    employee = models.ForeignKey(
        "registration.Employee",
        on_delete=models.CASCADE,
        db_column="employee_id",
        related_name="employees_beat",
    )
    beat = models.ForeignKey(
        "registration.Beat",
        on_delete=models.CASCADE,
        db_column="beat_id",
        related_name="employees_beat",
    )

    class Meta:
        managed = True
        db_table = "employees_beats"
