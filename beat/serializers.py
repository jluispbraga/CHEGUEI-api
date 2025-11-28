from core import serializers
from registration import serializers as reg_serializers
from beat.models import Journey, JourneyRecord


class JourneySerializer(serializers.SerializerBase):
    class Meta:
        model = Journey
        fields = '__all__'

    expandable_fields = {
        'employee': reg_serializers.EmployeeSerializer,
    }

class JourneyRecordSerializer(serializers.SerializerBase):
    class Meta:
        model = JourneyRecord
        fields = '__all__'

