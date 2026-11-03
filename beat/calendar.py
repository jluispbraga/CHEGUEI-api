"""
Calendário de dias sem expediente: feriados nacionais (calculados) + feriados locais e dias ponte
cadastrados em `Holiday` (para todas as empresas ou para uma empresa específica).
"""

import datetime
from dataclasses import dataclass

from django.db.models import F, Q

NATIONAL = "national"

# Feriados nacionais de data fixa (Leis 662/1949, 6.802/1980 e 14.759/2023).
FIXED_NATIONAL_HOLIDAYS = {
    (1, 1): "Confraternização Universal",
    (4, 21): "Tiradentes",
    (5, 1): "Dia do Trabalho",
    (9, 7): "Independência do Brasil",
    (10, 12): "Nossa Senhora Aparecida",
    (11, 2): "Finados",
    (11, 15): "Proclamação da República",
    (11, 20): "Dia Nacional de Zumbi e da Consciência Negra",
    (12, 25): "Natal",
}


@dataclass(frozen=True)
class NonWorkingDay:
    date: datetime.date
    name: str
    kind: str  # "national", "holiday" ou "bridge"
    holiday_id: int | None = None  # cadastro em `Holiday` (None para feriado nacional)
    enterprise_id: int | None = None  # None = vale para todas as empresas


def easter_sunday(year: int) -> datetime.date:
    """Domingo de Páscoa pelo algoritmo de Meeus/Jones/Butcher (calendário gregoriano)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7  # noqa: E741 - nome do algoritmo original
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return datetime.date(year, month, day + 1)


def national_holidays(year: int) -> dict[datetime.date, str]:
    holidays = {datetime.date(year, month, day): name for (month, day), name in FIXED_NATIONAL_HOLIDAYS.items()}
    holidays[easter_sunday(year) - datetime.timedelta(days=2)] = "Sexta-feira Santa"
    return holidays


def non_working_days(start_date, end_date, enterprise_id=None) -> dict[datetime.date, NonWorkingDay]:
    """
    Dias sem expediente no período. Um cadastro em `Holiday` para a mesma data substitui o
    feriado nacional (ex.: para renomear); cadastros da empresa valem junto com os gerais.
    """
    from beat.models import Holiday

    days = {}
    for year in range(start_date.year, end_date.year + 1):
        for day, name in national_holidays(year).items():
            if start_date <= day <= end_date:
                days[day] = NonWorkingDay(day, name, NATIONAL)

    scope = Q(enterprise__isnull=True)
    if enterprise_id:
        scope |= Q(enterprise_id=enterprise_id)
    registered = Holiday.objects.filter(scope, is_active=True, date__gte=start_date, date__lte=end_date)
    # Os gerais (sem empresa) primeiro, para os da empresa prevalecerem na mesma data
    for holiday in registered.order_by(F("enterprise_id").asc(nulls_first=True)):
        days[holiday.date] = NonWorkingDay(holiday.date, holiday.name, holiday.kind, holiday.id, holiday.enterprise_id)
    return days
