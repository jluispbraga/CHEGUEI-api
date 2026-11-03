import datetime
from decimal import Decimal

from django.utils import timezone

from beat.calendar import non_working_days
from beat.models import (
    Holiday,
    Journey,
    JourneyRecord,
    PayrollRun,
    PayrollSnapshot,
)


def _time_diff_hours(t1, t2):
    if not t1 or not t2:
        return Decimal("0.0")
    # A data base é irrelevante para a diferença; uma data fixa evita depender do relógio.
    dt1 = datetime.datetime.combine(datetime.date.min, t1)
    dt2 = datetime.datetime.combine(datetime.date.min, t2)
    if dt2 < dt1:
        dt2 += datetime.timedelta(days=1)
    diff = (dt2 - dt1).total_seconds() / 3600.0
    return Decimal(str(round(diff, 2)))


def generate_time_mirror(employee, start_date, end_date):
    """
    Gera o espelho de ponto detalhado de um funcionário num período.
    """
    records = JourneyRecord.objects.filter(employee=employee, date__gte=start_date, date__lte=end_date).order_by("date")

    journey = Journey.objects.filter(employee=employee).first()

    # Expected hours logic simplified
    expected_hours_per_day = Decimal("8.0")
    if journey and journey.start_time and journey.end_time:
        expected = _time_diff_hours(journey.start_time, journey.end_time)
        # assuming 1 hour lunch
        expected_hours_per_day = max(Decimal("0.0"), expected - Decimal("1.0"))

    off_days = non_working_days(start_date, end_date, employee.enterprise_id)

    daily_details = []
    total_normal = Decimal("0.0")
    total_extra_50 = Decimal("0.0")
    total_extra_100 = Decimal("0.0")
    total_absences = Decimal("0.0")
    total_delays = Decimal("0.0")

    current_date = start_date
    records_by_date = {r.date: r for r in records}

    while current_date <= end_date:
        is_weekend = current_date.weekday() >= 5
        off_day = off_days.get(current_date)
        record = records_by_date.get(current_date)

        expected_today = Decimal("0.0") if is_weekend or off_day else expected_hours_per_day

        worked_today = Decimal("0.0")
        check_in = None
        lunch_start = None
        lunch_end = None
        check_out = None

        if record:
            check_in = record.check_in.strftime("%H:%M") if record.check_in else None
            lunch_start = record.lunch_start.strftime("%H:%M") if record.lunch_start else None
            lunch_end = record.lunch_end.strftime("%H:%M") if record.lunch_end else None
            check_out = record.check_out.strftime("%H:%M") if record.check_out else None

            p1 = _time_diff_hours(record.check_in, record.lunch_start if record.lunch_start else record.check_out)
            p2 = (
                _time_diff_hours(record.lunch_end, record.check_out)
                if record.lunch_start and record.lunch_end and record.check_out
                else Decimal("0.0")
            )
            worked_today = p1 + p2

        diff = worked_today - expected_today

        extra_50 = Decimal("0.0")
        extra_100 = Decimal("0.0")
        absence = Decimal("0.0")
        delay = Decimal("0.0")

        if diff > 0:
            # Domingo e feriado trabalhados valem 100% (Lei 605/1949, art. 9º). Dia ponte é
            # liberalidade da empresa, não feriado: trabalho nele é hora extra comum (50%).
            if current_date.weekday() == 6 or (off_day and off_day.kind != Holiday.KindChoices.BRIDGE):
                extra_100 = diff
            else:
                extra_50 = diff
        elif diff < 0:
            today_date = timezone.localdate()
            if not record:
                if current_date < today_date:
                    absence = abs(diff)
            else:
                if current_date < today_date or record.check_out is not None:
                    delay = abs(diff)

        total_normal += min(worked_today, expected_today)
        total_extra_50 += extra_50
        total_extra_100 += extra_100
        total_absences += absence
        total_delays += delay

        daily_details.append(
            {
                "date": current_date.isoformat(),
                "is_weekend": is_weekend,
                "holiday_name": off_day.name if off_day else None,
                "holiday_kind": off_day.kind if off_day else None,
                "expected_hours": float(expected_today),
                "worked_hours": float(worked_today),
                "check_in": check_in,
                "lunch_start": lunch_start,
                "lunch_end": lunch_end,
                "check_out": check_out,
                "locations": record.locations if record else {},
                "extra_50": float(extra_50),
                "extra_100": float(extra_100),
                "absence": float(absence),
                "delay": float(delay),
            }
        )

        current_date += datetime.timedelta(days=1)

    # Timebank fetch
    tb = getattr(employee, "time_bank", None)
    tb_balance = tb.balance_minutes if tb else 0

    return {
        "employee_id": employee.id,
        "employee_name": employee.user.name,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "summary": {
            "total_normal": float(total_normal),
            "total_extra_50": float(total_extra_50),
            "total_extra_100": float(total_extra_100),
            "total_absences": float(total_absences),
            "total_delays": float(total_delays),
            "time_bank_balance_minutes": tb_balance,
        },
        "daily_details": daily_details,
    }


def calculate_inss(salary):
    # Valores base 2024 simplificados
    salary = float(salary)
    inss = 0.0
    if salary <= 1412.00:
        inss = salary * 0.075
    elif salary <= 2666.68:
        inss = (1412.00 * 0.075) + ((salary - 1412.00) * 0.09)
    elif salary <= 4000.03:
        inss = (1412.00 * 0.075) + (1254.68 * 0.09) + ((salary - 2666.68) * 0.12)
    elif salary <= 7786.02:
        inss = (1412.00 * 0.075) + (1254.68 * 0.09) + (1333.35 * 0.12) + ((salary - 4000.03) * 0.14)
    else:
        inss = 908.85  # Teto
    return Decimal(str(round(inss, 2)))


def calculate_irrf(base_calc):
    base_calc = float(base_calc)
    irrf = 0.0
    if base_calc <= 2259.20:
        irrf = 0.0
    elif base_calc <= 2826.65:
        irrf = (base_calc * 0.075) - 169.44
    elif base_calc <= 3751.05:
        irrf = (base_calc * 0.15) - 381.44
    elif base_calc <= 4664.68:
        irrf = (base_calc * 0.225) - 662.77
    else:
        irrf = (base_calc * 0.275) - 896.00
    return Decimal(str(max(0.0, round(irrf, 2))))


def build_payroll_data(employee, competence_str):
    """
    Gera os dados da folha para o funcionário em uma competência (YYYY-MM).
    """
    year, month = map(int, competence_str.split("-"))
    start_date = datetime.date(year, month, 1)
    if month == 12:
        end_date = datetime.date(year + 1, 1, 1) - datetime.timedelta(days=1)
    else:
        end_date = datetime.date(year, month + 1, 1) - datetime.timedelta(days=1)

    mirror = generate_time_mirror(employee, start_date, end_date)
    summary = mirror["summary"]

    base_salary = employee.base_salary
    hourly_rate = base_salary / Decimal("220.0")

    # Earnings
    earnings = []
    earnings.append({"code": "001", "name": "Salário Base", "amount": float(base_salary)})

    extra_50_val = Decimal(summary["total_extra_50"]) * hourly_rate * Decimal("1.5")
    if extra_50_val > 0:
        earnings.append({"code": "101", "name": "Horas Extras 50%", "amount": float(round(extra_50_val, 2))})

    extra_100_val = Decimal(summary["total_extra_100"]) * hourly_rate * Decimal("2.0")
    if extra_100_val > 0:
        earnings.append({"code": "102", "name": "Horas Extras 100%", "amount": float(round(extra_100_val, 2))})

    total_earnings = base_salary + extra_50_val + extra_100_val

    # Deductions
    deductions = []

    absence_val = Decimal(summary["total_absences"] + summary["total_delays"]) * hourly_rate
    if absence_val > 0:
        deductions.append({"code": "201", "name": "Faltas e Atrasos", "amount": float(round(absence_val, 2))})

    inss_base = total_earnings
    inss_val = calculate_inss(inss_base)
    if inss_val > 0:
        deductions.append({"code": "202", "name": "INSS", "amount": float(inss_val)})

    irrf_base = total_earnings - inss_val
    irrf_val = calculate_irrf(irrf_base)
    if irrf_val > 0:
        deductions.append({"code": "203", "name": "IRRF", "amount": float(irrf_val)})

    # Vale Transporte
    if employee.transport_voucher:
        vt_legal_limit = base_salary * (employee.transport_voucher_discount_percentage / Decimal("100.0"))
        # Calculate days worked
        days_worked = sum(1 for d in mirror["daily_details"] if d["worked_hours"] > 0)
        vt_real_cost = Decimal(days_worked) * employee.transport_voucher_daily_rate
        vt_discount = min(vt_legal_limit, vt_real_cost)
        if vt_discount > 0:
            deductions.append({"code": "204", "name": "Vale Transporte", "amount": float(round(vt_discount, 2))})

    total_deductions = sum(Decimal(str(d["amount"])) for d in deductions)
    net_salary = total_earnings - total_deductions

    # FGTS (not deducted from net, company pays it)
    fgts_val = total_earnings * Decimal("0.08")

    return {
        "employee_id": employee.id,
        "competence": competence_str,
        "gross_salary": float(round(total_earnings, 2)),
        "net_salary": float(round(net_salary, 2)),
        "fgts": float(round(fgts_val, 2)),
        "earnings": earnings,
        "deductions": deductions,
        "time_summary": summary,
    }


def close_payroll(employee, competence_str):
    run, _created = PayrollRun.objects.get_or_create(
        employee=employee, competence=competence_str, defaults={"status": PayrollRun.StatusChoices.OPEN}
    )

    if run.status == PayrollRun.StatusChoices.LOCKED:
        raise Exception("Esta folha já está bloqueada e não pode ser recalculada.")

    data = build_payroll_data(employee, competence_str)

    snapshot, _ = PayrollSnapshot.objects.update_or_create(
        payroll_run=run,
        defaults={
            "gross_salary": Decimal(str(data["gross_salary"])),
            "net_salary": Decimal(str(data["net_salary"])),
            "earnings": data["earnings"],
            "deductions": data["deductions"],
            "time_summary": data["time_summary"],
        },
    )

    run.status = PayrollRun.StatusChoices.CLOSED
    run.save()

    import hashlib
    import json

    content_to_hash = json.dumps(
        {
            "gross": float(snapshot.gross_salary),
            "net": float(snapshot.net_salary),
            "e": snapshot.earnings,
            "d": snapshot.deductions,
        },
        sort_keys=True,
    )
    snapshot.hash_id = hashlib.sha256(content_to_hash.encode()).hexdigest()
    snapshot.save()

    return run, snapshot
