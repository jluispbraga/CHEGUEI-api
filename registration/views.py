from rest_framework import viewsets

from registration import models, serializers, filters

class EnterpriseView(viewsets.ModelViewSet):
    queryset = models.Enterprise.objects.all()
    serializer_class = serializers.EnterpriseSerializer
    filterset_class = filters.EnterpriseFilters
    ordering_fields = '__all__'
    ordering = ('-id',)


class EmployeeView(viewsets.ModelViewSet):
    queryset = models.Employee.objects.all()
    serializer_class = serializers.EmployeeSerializer
    filterset_class = filters.EmployeeFilters
    ordering_fields = '__all__'
    ordering = ('-id',)

    queryset = queryset.prefetch_related('user', 'enterprise')
    permit_list_expands = ['user', 'enterprise']

class BeatView(viewsets.ModelViewSet):
    queryset = models.Beat.objects.all()
    serializer_class = serializers.BeatSerializer
    filterset_class = filters.BeatFilters
    ordering_fields = '__all__'
    ordering = ('-id',)

class EmployeeBeatView(viewsets.ModelViewSet):
    queryset = models.EmployeeBeat.objects.all()
    serializer_class = serializers.EmployeeBeatSerializer
    filterset_class = filters.BeatFilters
    ordering_fields = '__all__'
    ordering = ('-id',)
