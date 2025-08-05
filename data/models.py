from django.db import models

from core.models import BaseModel

class Enterprise(BaseModel):
    name = models.CharField(
        db_column='username',
        max_length=256,
        null=False,
    )

    class Meta:
        managed = True
        db_table = 'enterprises'


class Employee(BaseModel):
    active = models.BooleanField(
        db_column='active',
        default=True
    )
    enrollment = models.CharField(
        db_column='registration',
        null=True,
        max_length=256,
    )
    user = models.ForeignKey(
        'core.User',
        on_delete=models.DO_NOTHING,
        db_column='user_id',
        null=False,
    ),
    enterprise = models.ForeignKey(
        'data.Enterprise',
        on_delete=models.DO_NOTHING,
        db_column='enterprise_id',
        null=False,
    ),
    registry = models.ManyToManyField(
        'data.Beat',
        through='EmployeeBeat',
        blank=True,
        related_name='employee_set',
        related_query_name="employee",
    )

    class Meta:
        managed = True
        db_table = 'employees'


class Beat(BaseModel):
    class TYPE(models.TextChoices):
        ENTRY = 'en', 'Entrada',
        EXIT = 'ex', 'Saída',
        LUNCH = 'lu', 'Saída para almoço',
        RETURN_LUCH = 'rl', 'Retorno do almoço',

    type = models.CharField(
        db_column='type',
        choices=TYPE.choices,
        null=False,
        max_length=2,
    )
    registry = models.ManyToManyField(
        'data.Employee',
        through='EmployeeBeat',
        blank=True,
        related_name='beat_set',
        related_query_name="beat",
    )

    class Meta:
        managed = True
        db_table = 'beats'


class EmployeeBeat(BaseModel):
    date = models.DateField(
        db_column='date',
        null=False,
    )
    employee = models.ForeignKey(
        'data.Employee',
        on_delete=models.DO_NOTHING,
        db_column='employee_id',
        related_name='employees_beat',
    )
    beat = models.ForeignKey(
        'data.Beat',
        on_delete=models.DO_NOTHING,
        db_column='beat_id',
        related_name='employees_beat',
    )

    class Meta:
        managed = True
        db_table = 'employees_beats'
