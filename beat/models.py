from datetime import datetime, date

from django.db import models
from django.db.models import Choices

from core.models import BaseModel


class Journey(BaseModel):
    # Lembrete - CLT estabelece limite de 8h diarias e 44h semanais.

    class ScaleChoices(Choices):
        FIVE_X_TWO = '5x2' # Trabalha 5 dias e folga 2 | 8 horas por dia (40 ou 44 horas semanais)
        FIVE_X_ONE = '5x1' # Trabalha 5 dias e folga 1 | 7h20 por dia (44 semanais).
        SIX_X_ONE = '6x1'  # Trabalha 6 dias e folga 1 | Até 8 horas diárias (44 semanais).
        SIX_X_TWO = '6x2'  # Trabalha 6 dias e folga 2 | 8 horas diárias.
        FOUR_X_TWO = '4x2' # Trabalha 4 dias e folga 2 | 10 ou 12 horas por dia.
        TWO_X_TWO = '2x2'  # Trabalha 2 dias e folga 2 | 12h por dia
        TWELVE_X_THIRTY_SIX = '12x36' # Trabalha 12 dias e folga 36 | Média de 42 horas semanais.

    employee = models.ForeignKey(
        'registration.Employee',
        on_delete=models.DO_NOTHING,
        db_column='user_id',
        related_name='journeys',
    )
    scale = models.CharField(
        choices=ScaleChoices.choices,
        default=ScaleChoices.SIX_X_ONE,
        max_length=100,
    )
    start_time = models.TimeField(
        verbose_name='Hora de início',
    )
    end_time = models.TimeField(
        verbose_name='Hora de término',
    )

    class Meta:
        managed = True
        db_table = 'journey'
        verbose_name = 'Jornada'

    def __str__(self):
        return f"{self.employee} - {self.scale} ({self.start_time} às {self.end_time})"


class JourneyRecord(BaseModel):
    journey = models.ForeignKey(
        Journey,
        on_delete=models.CASCADE,
        related_name='records',
        verbose_name='Jornada'
    )
    date = models.DateField()
    check_in = models.TimeField(null=True, blank=True)
    check_out = models.TimeField(null=True, blank=True)

    class Meta:
        managed = True
        db_table = 'journey_record'
        verbose_name = 'Registro de Jornada'
        unique_together = ('journey', 'date')

    def __str__(self):
        return f"{self.journey.employee} - {self.date} ({self.check_in} às {self.check_out})"
