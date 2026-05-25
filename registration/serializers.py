from core import serializers
from registration import models


class EnterpriseSerializer(serializers.SerializerBase):
    class Meta:
        model = models.Enterprise
        fields = '__all__'


class EmployeeSerializer(serializers.SerializerBase):
    class Meta:
        model = models.Employee
        fields = '__all__'

    expandable_fields = {
        'user': serializers.UserSerializer,
        'enterprise': EnterpriseSerializer
    }

class BeatSerializer(serializers.SerializerBase):
    class Meta:
        model = models.Beat
        fields = '__all__'


class EmployeeBeatSerializer(serializers.SerializerBase):
    class Meta:
        model = models.EmployeeBeat
        fields = '__all__'

    expandable_fields = {
        'beat': BeatSerializer
    }
