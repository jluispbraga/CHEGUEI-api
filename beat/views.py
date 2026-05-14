from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status, viewsets

from core.models import User
from registration.models import Employee, EmployeeBeat, Beat
from beat import models, serializers, filters

from datetime import datetime, date, timedelta


class JourneyView(viewsets.ModelViewSet):
    queryset = models.Journey.objects.all()
    serializer_class = serializers.JourneySerializer
    filterset_class = filters.JourneyFilter
    ordering_fields = '__all__'
    ordering = ('-id',)


class JourneyRecordView(viewsets.ModelViewSet):
    queryset = models.JourneyRecord.objects.all().select_related(
        'employee', 'employee__user', 'employee__enterprise'
    )
    serializer_class = serializers.JourneyRecordSerializer
    filterset_class = filters.JourneyRecordFilter
    ordering_fields = '__all__'
    ordering = ('-date',)

    @action(detail=False, methods=['get'], url_path='absences')
    def absences(self, request):
        """
        Retorna os dias úteis do período indicando se o funcionário trabalhou ou não.
        Parâmetros (todos opcionais):
          - employee_id: ID do funcionário (se omitido, retorna todos os ativos)
          - start_date: data inicial YYYY-MM-DD (default: primeiro dia do mês atual)
          - end_date: data final YYYY-MM-DD (default: hoje)
        """
        employee_id = request.query_params.get('employee_id')
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')

        today = date.today()

        # Defaults: primeiro dia do mês atual → hoje
        try:
            start_date = date.fromisoformat(start_date_str) if start_date_str else today.replace(day=1)
            end_date = date.fromisoformat(end_date_str) if end_date_str else today
        except ValueError:
            return Response(
                {'error': 'Datas inválidas. Use o formato YYYY-MM-DD.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Filtra funcionários: específico ou todos os ativos
        if employee_id:
            try:
                employees = [Employee.objects.select_related('user', 'enterprise').get(id=employee_id)]
            except Employee.DoesNotExist:
                return Response(
                    {'error': f'Funcionário com id={employee_id} não encontrado.'},
                    status=status.HTTP_404_NOT_FOUND,
                )
        else:
            employees = list(Employee.objects.filter(active=True).select_related('user', 'enterprise'))

        # Dias úteis do período
        working_days = []
        current = start_date
        while current <= end_date:
            if current.weekday() < 5:  # 0=Seg, 4=Sex
                working_days.append(current)
            current += timedelta(days=1)

        # Registros existentes no período para os funcionários selecionados
        records_qs = models.JourneyRecord.objects.filter(
            employee__in=employees,
            date__gte=start_date,
            date__lte=end_date,
        ).values('employee_id', 'date')

        worked_set = {(r['employee_id'], r['date']) for r in records_qs}

        result = []
        for emp in employees:
            for day in working_days:
                worked = (emp.id, day) in worked_set
                result.append({
                    'date': day.isoformat(),
                    'employee_name': emp.user.name,
                    'employee_id': emp.id,
                    'worked': worked,
                })

        # Ordena por data, depois por nome
        result.sort(key=lambda x: (x['date'], x['employee_name']))

        # Aplica paginação padrão do DRF
        page = self.paginate_queryset(result)
        if page is not None:
            return self.get_paginated_response(page)
        return Response(result)

    @action(detail=False, methods=['post'], url_path='beat')
    def beat(self, request):
        username = request.data.get('username')

        if not username:
            return Response(
                {'error': 'O campo "username" é obrigatório.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return Response(
                {'error': f'Usuário "{username}" não encontrado.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        employee = Employee.objects.filter(user=user).first()
        if not employee:
            return Response(
                {'error': 'Nenhum funcionário vinculado a este usuário.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        today = datetime.now().date()

        last_employee_beat = (
            EmployeeBeat.objects
            .filter(employee=employee, date=today)
            .order_by('-created_at')
            .first()
        )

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

        journey_record, journey_beat_type = models.JourneyRecord.register_beat(employee)

        beat_type_labels = {
            'in':        'Entrada',
            'out':       'Saída',
            'lunch_end': 'Retorno do Almoço',
        }

        return Response({
            'beat_type': journey_beat_type,
            'beat_type_label': beat_type_labels.get(journey_beat_type, journey_beat_type),
            'record': {
                'id': employee_beat.id,
                'date': employee_beat.date,
                'type': beat_obj.get_type_display(),
                'created_at': employee_beat.created_at,
            },
        }, status=status.HTTP_200_OK)