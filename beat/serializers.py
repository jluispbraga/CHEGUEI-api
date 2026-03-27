from core.serializers import SerializerBase
from registration import serializers as reg_serializers
from beat.models import Journey, JourneyRecord


class JourneySerializer(SerializerBase):
    class Meta:
        model = Journey
        fields = '__all__'

    expandable_fields = {
        'employee': reg_serializers.EmployeeSerializer,
    }

class JourneyRecordSerializer(SerializerBase):
    class Meta:
        model = JourneyRecord
        fields = '__all__'

    expandable_fields = {
        'employee': reg_serializers.EmployeeSerializer,
        'enterprise': reg_serializers.EnterpriseSerializer,
    }