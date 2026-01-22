from rest_framework import viewsets
from beat import models, serializers, filters


class JourneyView(viewsets.ModelViewSet):
    queryset = models.Journey.objects.all()
    serializer_class = serializers.JourneySerializer
    filterset_class = filters.JourneyFilter
    ordering_fields = '__all__'
    ordering = ('-id',)


class JourneyRecordView(viewsets.ModelViewSet):
    queryset = models.JourneyRecord.objects.select_related('journey', 'journey__employee')
    serializer_class = serializers.JourneyRecordSerializer
    filterset_class = filters.JourneyRecordFilter
    ordering_fields = '__all__'
    ordering = ('-date',)
