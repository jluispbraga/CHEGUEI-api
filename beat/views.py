from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status, viewsets

from core.models import User
from registration.models import Employee, EmployeeBeat, Beat
from beat import models, serializers, filters

from datetime import datetime

class JourneyView(viewsets.ModelViewSet):
    queryset = models.Journey.objects.all()
    serializer_class = serializers.JourneySerializer
    filterset_class = filters.JourneyFilter
    ordering_fields = '__all__'
    ordering = ('-id',)


class JourneyRecordView(viewsets.ModelViewSet):
    queryset = models.JourneyRecord.objects.all()
    serializer_class = serializers.JourneyRecordSerializer
    filterset_class = filters.JourneyRecordFilter
    ordering_fields = '__all__'
    ordering = ('-date',)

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

        models.JourneyRecord.register_beat(employee)

        beat_type_map = {
            Beat.TYPE.ENTRY: 'in',
            Beat.TYPE.EXIT: 'out',
        }

        return Response({
            'beat_type': beat_type_map.get(next_type, next_type),
            'record': {
                'id': employee_beat.id,
                'date': employee_beat.date,
                'type': beat_obj.get_type_display(),
                'created_at': employee_beat.created_at,
            },
        }, status=status.HTTP_200_OK)