import hmac
from datetime import date, timedelta

from django.conf import settings
from django.contrib.auth.models import Group
from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from beat import filters, models, serializers
from beat.calendar import non_working_days
from beat.permissions import bridge_day_permission, can_manage_bridge_days, can_write_holiday_kind, is_admin
from registration.models import Beat, Employee, EmployeeBeat


def _beat_location(data):
    """
    Local enviado pelo app junto com a batida ({latitude, longitude, accuracy?}).
    Sem latitude/longitude (GPS negado, terminal fixo) a batida segue sem local;
    valores inválidos ou fora da faixa geram ValueError.
    """
    if not isinstance(data, dict):
        return None
    latitude, longitude = data.get("latitude"), data.get("longitude")
    if latitude is None and longitude is None:
        return None
    try:
        latitude, longitude = float(latitude), float(longitude)
    except (TypeError, ValueError):
        raise ValueError("Localização inválida: informe latitude e longitude numéricas.") from None
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise ValueError("Localização inválida: latitude ou longitude fora da faixa.")
    try:
        accuracy = float(data["accuracy"]) if data.get("accuracy") is not None else None
    except (TypeError, ValueError):
        accuracy = None
    return {
        "latitude": round(latitude, 6),
        "longitude": round(longitude, 6),
        # Raio de incerteza do GPS em metros (opcional)
        "accuracy": round(accuracy, 1) if accuracy is not None and accuracy >= 0 else None,
    }


class JourneyView(viewsets.ModelViewSet):
    queryset = models.Journey.objects.all()
    serializer_class = serializers.JourneySerializer
    filterset_class = filters.JourneyFilter
    search_fields = ("employee__user__name", "scale")
    ordering_fields = "__all__"
    ordering = ("-id",)


class HolidayView(viewsets.ModelViewSet):
    queryset = models.Holiday.objects.all().select_related("enterprise")
    serializer_class = serializers.HolidaySerializer
    filterset_class = filters.HolidayFilter
    search_fields = ("name", "enterprise__name")
    search_date_fields = ("date",)
    ordering_fields = "__all__"
    ordering = ("-date",)

    def _check_can_write(self, *kinds):
        for kind in kinds:
            if not can_write_holiday_kind(self.request.user, kind):
                raise PermissionDenied(
                    "Só administradores ou grupos autorizados podem definir dias ponte."
                    if kind == models.Holiday.KindChoices.BRIDGE
                    else "Só administradores podem cadastrar feriados."
                )

    def perform_create(self, serializer):
        self._check_can_write(serializer.validated_data.get("kind", models.Holiday.KindChoices.HOLIDAY))
        serializer.save()

    def perform_update(self, serializer):
        self._check_can_write(serializer.instance.kind, serializer.validated_data.get("kind", serializer.instance.kind))
        serializer.save()

    def perform_destroy(self, instance):
        self._check_can_write(instance.kind)
        instance.delete()

    @action(detail=False, methods=["get"], url_path="access")
    def access(self, request):
        """O que o usuário logado pode fazer no calendário (para a tela mostrar ou esconder ações)."""
        return Response(
            {
                "can_manage_bridge_days": can_manage_bridge_days(request.user),
                "can_manage_holidays": is_admin(request.user),
            }
        )

    @action(detail=False, methods=["get", "post"], url_path="bridge_permission_groups")
    def bridge_permission_groups(self, request):
        """
        GET: grupos ativos e se cada um pode definir dias ponte.
        POST {group_id, granted}: concede ou retira a permissão do grupo.
        Disponível para administradores e para quem já tem a permissão.
        """
        if not can_manage_bridge_days(request.user):
            raise PermissionDenied("Só administradores ou grupos autorizados podem gerenciar essa permissão.")
        permission = bridge_day_permission()
        if request.method == "POST":
            group = Group.objects.filter(id=request.data.get("group_id"), is_active=True).first()
            if group is None:
                return Response({"error": "Grupo não encontrado ou inativo."}, status=status.HTTP_404_NOT_FOUND)
            if request.data.get("granted") in (True, "true", "True", 1, "1"):
                group.permissions.add(permission)
            else:
                group.permissions.remove(permission)
        granted_ids = set(permission.group_set.values_list("id", flat=True))
        groups = Group.objects.filter(is_active=True).order_by("name")
        return Response([{"id": g.id, "name": g.name, "has_permission": g.id in granted_ids} for g in groups])

    @action(detail=False, methods=["get"], url_path="calendar")
    def calendar(self, request):
        """
        Dias sem expediente do período: feriados nacionais (automáticos) + cadastrados.
        Parâmetros: start_date e end_date (YYYY-MM-DD, obrigatórios) e enterprise_id (opcional).
        """
        try:
            start_date = date.fromisoformat(request.query_params.get("start_date", ""))
            end_date = date.fromisoformat(request.query_params.get("end_date", ""))
        except ValueError:
            return Response(
                {"error": "Informe start_date e end_date no formato YYYY-MM-DD."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        days = non_working_days(start_date, end_date, request.query_params.get("enterprise_id"))
        return Response(
            [
                {
                    "date": d.date.isoformat(),
                    "name": d.name,
                    "kind": d.kind,
                    "holiday_id": d.holiday_id,
                    "enterprise_id": d.enterprise_id,
                }
                for d in sorted(days.values(), key=lambda d: d.date)
            ]
        )


class JourneyRecordView(viewsets.ModelViewSet):
    queryset = models.JourneyRecord.objects.all().select_related("employee", "employee__user", "employee__enterprise")
    serializer_class = serializers.JourneyRecordSerializer
    filterset_class = filters.JourneyRecordFilter
    search_fields = ("employee__user__name", "employee__enterprise__name")
    search_date_fields = ("date",)
    ordering_fields = "__all__"
    ordering = ("-date",)

    ADJUSTABLE_FIELDS = ("date", "check_in", "lunch_start", "lunch_end", "check_out")
    MIN_JUSTIFICATION_LENGTH = 5

    def _justification(self):
        text = str(self.request.data.get("justification") or "").strip()
        if len(text) < self.MIN_JUSTIFICATION_LENGTH:
            raise ValidationError({"justification": "Informe a justificativa do ajuste (mínimo de 5 caracteres)."})
        return text

    def _snapshot(self, record):
        return {
            name: str(getattr(record, name)) if getattr(record, name) is not None else None
            for name in self.ADJUSTABLE_FIELDS
        }

    def _register(self, record, before, justification):
        after = self._snapshot(record)
        changes = {k: {"from": before.get(k), "to": after[k]} for k in after if before.get(k) != after[k]}
        models.JourneyRecordAdjustment.objects.create(
            record=record, author=self.request.user, justification=justification, changes=changes
        )

    def perform_create(self, serializer):
        justification = self._justification()
        with transaction.atomic():
            record = serializer.save()
            self._register(record, {}, justification)

    def perform_update(self, serializer):
        justification = self._justification()
        with transaction.atomic():
            before = self._snapshot(serializer.instance)
            record = serializer.save()
            self._register(record, before, justification)

    @action(detail=True, methods=["get"], url_path="history")
    def history(self, request, pk=None):
        """Histórico de ajustes manuais do registro (mais recente primeiro)."""
        record = self.get_object()
        return Response(
            [
                {
                    "id": a.id,
                    "author": a.author.name if a.author else None,
                    "justification": a.justification,
                    "changes": a.changes,
                    "created_at": a.created_at,
                }
                for a in record.adjustments.select_related("author")
            ]
        )

    @action(detail=False, methods=["get"], url_path="absences")
    def absences(self, request):
        """
        Retorna os dias úteis do período indicando se o funcionário trabalhou ou não.
        Parâmetros (todos opcionais):
          - employee_id: ID do funcionário (se omitido, retorna todos os ativos)
          - start_date: data inicial YYYY-MM-DD (default: primeiro dia do mês atual)
          - end_date: data final YYYY-MM-DD (default: hoje)
        """
        employee_id = request.query_params.get("employee_id")
        start_date_str = request.query_params.get("start_date")
        end_date_str = request.query_params.get("end_date")

        today = timezone.localdate()

        # Defaults: primeiro dia do mês atual → hoje
        try:
            start_date = date.fromisoformat(start_date_str) if start_date_str else today.replace(day=1)
            end_date = date.fromisoformat(end_date_str) if end_date_str else today
        except ValueError:
            return Response(
                {"error": "Datas inválidas. Use o formato YYYY-MM-DD."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Filtra funcionários: específico ou todos os ativos
        if employee_id:
            try:
                employees = [Employee.objects.select_related("user", "enterprise").get(id=employee_id)]
            except Employee.DoesNotExist:
                return Response(
                    {"error": f"Funcionário com id={employee_id} não encontrado."},
                    status=status.HTTP_404_NOT_FOUND,
                )
        else:
            employees = list(Employee.objects.filter(active=True).select_related("user", "enterprise"))

        # Dias úteis do período (seg a sex), sem os feriados e dias ponte de cada empresa
        weekdays = []
        current = start_date
        while current <= end_date:
            if current.weekday() < 5:  # 0=Seg, 4=Sex
                weekdays.append(current)
            current += timedelta(days=1)
        off_days_by_enterprise = {
            enterprise_id: non_working_days(start_date, end_date, enterprise_id)
            for enterprise_id in {emp.enterprise_id for emp in employees}
        }

        # Registros existentes no período para os funcionários selecionados
        records_qs = models.JourneyRecord.objects.filter(
            employee__in=employees,
            date__gte=start_date,
            date__lte=end_date,
        ).values("employee_id", "date")

        worked_set = {(r["employee_id"], r["date"]) for r in records_qs}

        result = []
        for emp in employees:
            off_days = off_days_by_enterprise[emp.enterprise_id]
            for day in (d for d in weekdays if d not in off_days):
                worked = (emp.id, day) in worked_set
                result.append(
                    {
                        "date": day.isoformat(),
                        "employee_name": emp.user.name,
                        "employee_id": emp.id,
                        "worked": worked,
                    }
                )

        # Ordena por data, depois por nome
        result.sort(key=lambda x: (x["date"], x["employee_name"]))

        # Aplica paginação padrão do DRF
        page = self.paginate_queryset(result)
        if page is not None:
            return self.get_paginated_response(page)
        return Response(result)

    @action(detail=False, methods=["get"], url_path="today_summary")
    def today_summary(self, request):
        """Indicadores do dia para a tela Início: presentes, ausentes, batidas pendentes e total de batidas."""
        today = timezone.localdate()
        employees = list(Employee.objects.filter(active=True))
        records = models.JourneyRecord.objects.filter(date=today, employee__in=employees, check_in__isnull=False)
        present_ids = {r.employee_id for r in records}
        pending = sum(1 for r in records if r.check_out is None)
        working_day = today.weekday() < 5 and not any(
            today in non_working_days(today, today, e) for e in {emp.enterprise_id for emp in employees}
        )
        total_beats = sum(
            1 for r in records for name in ("check_in", "lunch_start", "lunch_end", "check_out") if getattr(r, name)
        )
        return Response(
            {
                "date": today.isoformat(),
                "employees": len(employees),
                "present": len(present_ids),
                "absent": max(len(employees) - len(present_ids), 0) if working_day else 0,
                "pending_checkout": pending,
                "beats": total_beats,
                "working_day": working_day,
            }
        )

    # Público para terminais de hardware: a autorização é feita no corpo da ação
    # (token do usuário ou X-Hardware-Api-Key quando a batida é por username).
    @action(detail=False, methods=["post"], url_path="beat", permission_classes=[AllowAny])
    def beat(self, request):
        user = request.user
        username = request.data.get("username") if hasattr(request, "data") and isinstance(request.data, dict) else None

        if username:
            device_key = request.headers.get("X-Hardware-Api-Key", "")
            expected_key = settings.HARDWARE_API_KEY
            if not expected_key or not hmac.compare_digest(device_key, expected_key):
                return Response(
                    {"error": "Acesso negado. Chave de dispositivo não fornecida ou inválida."},
                    status=status.HTTP_401_UNAUTHORIZED,
                )
            employee = Employee.objects.filter(user__username=username).first()
            if not employee:
                return Response(
                    {"error": f"Nenhum funcionário encontrado com o usuário '{username}'."},
                    status=status.HTTP_404_NOT_FOUND,
                )
        elif user and user.is_authenticated:
            employee = Employee.objects.filter(user=user).first()
            if not employee:
                return Response(
                    {"error": "Nenhum funcionário vinculado a este usuário."},
                    status=status.HTTP_404_NOT_FOUND,
                )
        else:
            return Response(
                {"error": "Acesso negado. Token não fornecido ou inválido."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            location = _beat_location(request.data)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        today = timezone.localdate()

        last_employee_beat = EmployeeBeat.objects.filter(employee=employee, date=today).order_by("-created_at").first()

        if last_employee_beat is None:
            next_type = Beat.TYPE.ENTRY
        elif last_employee_beat.beat.type == Beat.TYPE.ENTRY:
            next_type = Beat.TYPE.EXIT
        else:
            next_type = Beat.TYPE.ENTRY

        beat_obj = Beat.objects.create(type=next_type)
        employee_beat = EmployeeBeat.objects.create(
            employee=employee,
            beat=beat_obj,
            date=today,
        )

        _journey_record, journey_beat_type = models.JourneyRecord.register_beat(employee, location=location)

        beat_type_labels = {
            "in": "Entrada",
            "out": "Saída",
            "lunch_end": "Retorno do Almoço",
        }

        return Response(
            {
                "beat_type": journey_beat_type,
                "beat_type_label": beat_type_labels.get(journey_beat_type, journey_beat_type),
                "record": {
                    "id": employee_beat.id,
                    "date": employee_beat.date,
                    "type": beat_obj.get_type_display(),
                    "created_at": employee_beat.created_at,
                },
            },
            status=status.HTTP_200_OK,
        )


class PayrollViewSet(viewsets.ViewSet):
    @action(detail=False, methods=["get"])
    def mirror(self, request):
        employee_id = request.query_params.get("employee_id")
        start_date_str = request.query_params.get("start_date")
        end_date_str = request.query_params.get("end_date")

        if not all([employee_id, start_date_str, end_date_str]):
            return Response({"error": "employee_id, start_date, and end_date are required"}, status=400)

        from registration.models import Employee

        employee = Employee.objects.filter(id=employee_id).first()
        if not employee:
            return Response({"error": "Employee not found"}, status=404)

        try:
            start_date = date.fromisoformat(start_date_str)
            end_date = date.fromisoformat(end_date_str)
        except ValueError:
            return Response({"error": "Invalid date format"}, status=400)

        from beat.services import generate_time_mirror

        data = generate_time_mirror(employee, start_date, end_date)
        return Response(data)

    @action(detail=False, methods=["get"])
    def list_runs(self, request):
        employee_id = request.query_params.get("employee_id")
        competence = request.query_params.get("competence")

        qs = models.PayrollRun.objects.select_related("employee__user", "snapshot")
        if employee_id:
            qs = qs.filter(employee_id=employee_id)
        if competence:
            qs = qs.filter(competence=competence)

        results = []
        for run in qs:
            snap = getattr(run, "snapshot", None)
            results.append(
                {
                    "id": run.id,
                    "employee_id": run.employee.id,
                    "employee_name": run.employee.user.name,
                    "competence": run.competence,
                    "status": run.status,
                    "gross_salary": snap.gross_salary if snap else None,
                    "net_salary": snap.net_salary if snap else None,
                    "hash": snap.hash_id if snap else None,
                }
            )
        return Response({"results": results})

    @action(detail=False, methods=["post"])
    def close(self, request):
        employee_id = request.data.get("employee_id")
        competence = request.data.get("competence")

        if not employee_id or not competence:
            return Response({"error": "employee_id and competence are required"}, status=400)

        from registration.models import Employee

        employee = Employee.objects.filter(id=employee_id).first()
        if not employee:
            return Response({"error": "Employee not found"}, status=404)

        from beat.services import close_payroll

        try:
            run, snapshot = close_payroll(employee, competence)
            return Response(
                {
                    "message": "Payroll closed successfully",
                    "payroll_run_id": run.id,
                    "hash": snapshot.hash_id,
                    "net_salary": snapshot.net_salary,
                },
                status=201,
            )
        except Exception as e:
            return Response({"error": str(e)}, status=400)

    @action(detail=True, methods=["get"])
    def details(self, request, pk=None):
        run = models.PayrollRun.objects.filter(id=pk).first()
        if not run:
            return Response({"error": "Payroll run not found"}, status=404)

        snap = getattr(run, "snapshot", None)
        if not snap:
            return Response({"error": "Snapshot not found"}, status=404)

        return Response(
            {
                "run_id": run.id,
                "employee_name": run.employee.user.name,
                "employee_cpf": run.employee.cpf,
                "employee_role": run.employee.role,
                "enterprise_name": run.employee.enterprise.name,
                "enterprise_cnpj": run.employee.enterprise.cnpj,
                "competence": run.competence,
                "status": run.status,
                "gross_salary": snap.gross_salary,
                "net_salary": snap.net_salary,
                "earnings": snap.earnings,
                "deductions": snap.deductions,
                "time_summary": snap.time_summary,
                "hash": snap.hash_id,
            }
        )
