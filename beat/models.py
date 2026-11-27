from django.conf import settings
from django.db import models, transaction
from django.db.models import Choices
from django.utils import timezone

from core.models import BaseModel


class Journey(BaseModel):
    # Lembrete - CLT estabelece limite de 8h diarias e 44h semanais.

    class ScaleChoices(models.TextChoices):
        FIVE_X_TWO = "5x2", "Escala 5x2"
        FIVE_X_ONE = "5x1", "Escala 5x1"
        SIX_X_ONE = "6x1", "Escala 6x1"
        SIX_X_TWO = "6x2", "Escala 6x2"
        FOUR_X_TWO = "4x2", "Escala 4x2"
        TWO_X_TWO = "2x2", "Escala 2x2"
        TWELVE_X_THIRTY_SIX = "12x36", "Escala 12x36"

    employee = models.ForeignKey(
        "registration.Employee",
        on_delete=models.CASCADE,
        db_column="user_id",
        related_name="journeys",
    )
    scale = models.CharField(
        choices=ScaleChoices.choices,
        default=ScaleChoices.SIX_X_ONE,
        max_length=100,
    )
    start_time = models.TimeField(
        verbose_name="Hora de início",
    )
    end_time = models.TimeField(
        verbose_name="Hora de término",
    )

    class Meta:
        managed = True
        db_table = "journey"
        verbose_name = "Jornada"

    def __str__(self):
        return f"{self.employee} - {self.scale} ({self.start_time} às {self.end_time})"


class JourneyRecord(BaseModel):
    class BeatChoices(Choices):
        CHECK_IN = "in", "Entrada"
        CHECK_OUT = "out", "Saída"
        LUNCH_START = "lunch_start", "Saída para Almoço"
        LUNCH_END = "lunch_end", "Retorno do Almoço"

    employee = models.ForeignKey(
        "registration.Employee",
        on_delete=models.CASCADE,
        related_name="journey_records",
        verbose_name="Funcionário",
        null=True,
    )
    date = models.DateField()
    check_in = models.TimeField(null=True, blank=True)
    lunch_start = models.TimeField(null=True, blank=True, verbose_name="Saída para Almoço")
    lunch_end = models.TimeField(null=True, blank=True, verbose_name="Retorno do Almoço")
    check_out = models.TimeField(null=True, blank=True)
    # Onde cada marcação foi feita, por campo: {"check_in": {"latitude", "longitude", "accuracy"}, ...}.
    # Só batidas pelo app trazem local; terminais fixos e lançamentos manuais ficam sem.
    locations = models.JSONField(default=dict, blank=True, verbose_name="Locais das marcações")

    class Meta:
        managed = True
        db_table = "journey_record"
        verbose_name = "Registro de Jornada"
        ordering = ["date", "created_at"]

    def __str__(self):
        return f"{self.employee} - {self.date} ({self.check_in} às {self.check_out})"

    @classmethod
    def register_beat(cls, employee, location=None):
        """
        Máquina de estados para um único JourneyRecord por dia (seg):
          Batida 1 (ENTRADA)  → check_in
          Batida 2 (SAÍDA)    → check_out  [provisório - pode ser almoço]
          Batida 3 (ENTRADA)  → reclassifica: check_out → lunch_start, define lunch_end
          Batida 4 (SAÍDA)    → check_out  [definitivo]
        `location` (opcional) é guardado em `locations` sob o mesmo campo da marcação
        e acompanha a reclassificação da batida 2.
        """

        def with_location(locations, field):
            return {**locations, field: location} if location else locations

        with transaction.atomic():
            now = timezone.localtime()
            today = now.date()
            now_time = now.time()

            record = (
                cls.objects.select_for_update()
                .filter(
                    employee=employee,
                    date=today,
                )
                .order_by("created_at")
                .first()
            )

            # ── Batida 1: nenhum registro hoje → cria com check_in ────────────────
            if record is None:
                new = cls.objects.create(
                    employee=employee, date=today, check_in=now_time, locations=with_location({}, "check_in")
                )
                return new, "in"

            # ── Batida 2: tem check_in, sem check_out → provisório (pode ser almoço)
            if record.check_in and not record.check_out and not record.lunch_start:
                record.check_out = now_time
                record.locations = with_location(record.locations, "check_out")
                record.save(update_fields=["check_out", "locations", "updated_at"])
                return record, "out"

            # ── Batida 3: tem check_in + check_out provisório → é almoço!
            #    Reclassifica check_out como lunch_start e registra lunch_end.
            if record.check_in and record.check_out and not record.lunch_start:
                record.lunch_start = record.check_out  # retroativo
                record.lunch_end = now_time
                record.check_out = None
                locations = dict(record.locations)
                if "check_out" in locations:
                    locations["lunch_start"] = locations.pop("check_out")
                record.locations = with_location(locations, "lunch_end")
                record.save(update_fields=["lunch_start", "lunch_end", "check_out", "locations", "updated_at"])
                return record, "lunch_end"

            # ── Batida 4: tem almoço registrado, sem check_out → fim do dia ───────
            if record.lunch_start and record.lunch_end and not record.check_out:
                record.check_out = now_time
                record.locations = with_location(record.locations, "check_out")
                record.save(update_fields=["check_out", "locations", "updated_at"])
                return record, "out"

            # ── Fallback: registro do dia já está completo (edge case) ─────────────
            new = cls.objects.create(
                employee=employee, date=today, check_in=now_time, locations=with_location({}, "check_in")
            )
            return new, "in"


class TimeBank(BaseModel):
    employee = models.OneToOneField(
        "registration.Employee", on_delete=models.CASCADE, related_name="time_bank", verbose_name="Funcionário"
    )
    balance_minutes = models.IntegerField(default=0, verbose_name="Saldo em Minutos")

    class Meta:
        managed = True
        db_table = "time_bank"
        verbose_name = "Banco de Horas"

    def __str__(self):
        return f"Banco de Horas - {self.employee.user.name}"


class TimeBankEntry(BaseModel):
    time_bank = models.ForeignKey(TimeBank, on_delete=models.CASCADE, related_name="entries")
    date = models.DateField()
    amount_minutes = models.IntegerField(verbose_name="Minutos (Positivo ou Negativo)")
    description = models.CharField(max_length=255)

    class Meta:
        managed = True
        db_table = "time_bank_entry"
        verbose_name = "Entrada de Banco de Horas"
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"{self.date} - {self.amount_minutes}min"


class PayrollRun(BaseModel):
    class StatusChoices(models.TextChoices):
        OPEN = "OPEN", "Aberto"
        CLOSED = "CLOSED", "Fechado"
        LOCKED = "LOCKED", "Bloqueado"

    employee = models.ForeignKey("registration.Employee", on_delete=models.CASCADE, related_name="payroll_runs")
    competence = models.CharField(max_length=7, verbose_name="Competência (YYYY-MM)")
    status = models.CharField(max_length=10, choices=StatusChoices.choices, default=StatusChoices.OPEN)

    class Meta:
        managed = True
        db_table = "payroll_run"
        verbose_name = "Rodada de Folha"
        unique_together = ("employee", "competence")

    def __str__(self):
        return f"Folha {self.competence} - {self.employee.user.name} ({self.status})"


class PayrollSnapshot(BaseModel):
    payroll_run = models.OneToOneField(PayrollRun, on_delete=models.CASCADE, related_name="snapshot")
    gross_salary = models.DecimalField(max_digits=12, decimal_places=2, default=0.0)
    net_salary = models.DecimalField(max_digits=12, decimal_places=2, default=0.0)
    deductions = models.JSONField(default=list)
    earnings = models.JSONField(default=list)
    time_summary = models.JSONField(default=dict)
    hash_id = models.CharField(max_length=256, null=True, blank=True)

    class Meta:
        managed = True
        db_table = "payroll_snapshot"
        verbose_name = "Snapshot da Folha"

    def __str__(self):
        return f"Snapshot - {self.payroll_run}"


class Holiday(BaseModel):
    """
    Dia sem expediente cadastrado pela empresa: feriado estadual/municipal ou dia ponte.
    Os feriados nacionais são calculados em `beat.calendar` e não precisam ser cadastrados.
    """

    class KindChoices(models.TextChoices):
        HOLIDAY = "holiday", "Feriado"
        BRIDGE = "bridge", "Dia ponte"

    date = models.DateField(verbose_name="Data")
    name = models.CharField(max_length=150, verbose_name="Descrição")
    kind = models.CharField(
        max_length=20, choices=KindChoices.choices, default=KindChoices.HOLIDAY, verbose_name="Tipo"
    )
    enterprise = models.ForeignKey(
        "registration.Enterprise",
        on_delete=models.CASCADE,
        related_name="holidays",
        null=True,
        blank=True,
        verbose_name="Empresa (vazio = todas)",
    )

    class Meta:
        managed = True
        db_table = "holiday"
        verbose_name = "Feriado / dia ponte"
        ordering = ["date"]
        permissions = [
            ("manage_bridge_day", "Pode definir dias ponte e escolher os grupos que também podem"),
        ]

    def __str__(self):
        return f"{self.date:%d/%m/%Y} - {self.name}"


class JourneyRecordAdjustment(models.Model):
    """Histórico de ajustes manuais de um registro de ponto (quem, quando, por quê e o que mudou)."""

    record = models.ForeignKey(JourneyRecord, on_delete=models.CASCADE, related_name="adjustments")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="journey_adjustments"
    )
    justification = models.TextField()
    # {"campo": {"from": valor_anterior, "to": valor_novo}}
    changes = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "journey_record_adjustment"
        ordering = ("-created_at", "-id")
