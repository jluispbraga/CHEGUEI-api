from rest_framework import serializers

from beat.models import Holiday, Journey, JourneyRecord
from core.serializers import SerializerBase
from registration import serializers as reg_serializers


class JourneySerializer(SerializerBase):
    class Meta:
        model = Journey
        fields = "__all__"

    expandable_fields = {
        "employee": reg_serializers.EmployeeSerializer,
    }


def _time_to_minutes(t) -> int | None:
    """Converte time ou string 'HH:MM(:SS)' para minutos. Retorna None se inválido."""
    if t is None:
        return None
    if hasattr(t, "hour"):  # datetime.time
        return t.hour * 60 + t.minute
    try:
        parts = str(t).split(":")
        return int(parts[0]) * 60 + int(parts[1])
    except (ValueError, IndexError):
        return None


def _calc_lunch_break(check_in, check_out) -> int:
    """
    Calcula o intervalo de almoço CLT com base na duração bruta (check_in → check_out).
      > 6h  → 60 minutos (mínimo obrigatório)
      4–6h  → 15 minutos
      ≤ 4h  → 0 minutos
    """
    in_min = _time_to_minutes(check_in)
    out_min = _time_to_minutes(check_out)
    if in_min is None or out_min is None:
        return 0
    gross_minutes = out_min - in_min
    if gross_minutes <= 0:
        return 0
    if gross_minutes > 360:  # > 6h
        return 60
    if gross_minutes > 240:  # 4h–6h
        return 15
    return 0  # ≤ 4h


class JourneyRecordSerializer(SerializerBase):
    # Minutos de intervalo de almoço que devem ser descontados (regra CLT)
    lunch_break_minutes = serializers.SerializerMethodField()
    # Minutos efetivamente trabalhados (bruto − almoço)
    worked_minutes = serializers.SerializerMethodField()

    class Meta:
        model = JourneyRecord
        fields = "__all__"
        # O local vem só da batida no app; edição manual do registro não pode forjá-lo.
        read_only_fields = ("locations",)

    expandable_fields = {
        "employee": (reg_serializers.EmployeeSerializer, {"expand": ["user", "enterprise"]}),
    }

    def get_lunch_break_minutes(self, obj: JourneyRecord) -> int:
        """
        Usa os campos reais (lunch_start/lunch_end) se disponíveis.
        Caso contrário, aplica a regra CLT com base na duração bruta.
        """
        if obj.lunch_start and obj.lunch_end:
            start = _time_to_minutes(obj.lunch_start)
            end = _time_to_minutes(obj.lunch_end)
            if start is not None and end is not None and end > start:
                return end - start
        # Fallback: regra CLT baseada na jornada bruta
        return _calc_lunch_break(obj.check_in, obj.check_out)

    def get_worked_minutes(self, obj: JourneyRecord) -> int | None:
        """
        Tempo líquido = (check_out - check_in) - intervalo de almoço real.
        """
        in_min = _time_to_minutes(obj.check_in)
        out_min = _time_to_minutes(obj.check_out)
        if in_min is None or out_min is None:
            return None
        gross = out_min - in_min
        if gross <= 0:
            return None
        lunch = self.get_lunch_break_minutes(obj)
        return max(0, gross - lunch)


class HolidaySerializer(SerializerBase):
    class Meta:
        model = Holiday
        fields = "__all__"

    expandable_fields = {
        "enterprise": reg_serializers.EnterpriseSerializer,
    }
