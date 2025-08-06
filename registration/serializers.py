from rest_framework import serializers

from registration import models

class EnterpriseSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Enterprise
        fields = '__all__'

class EmployeeSerializer(serializers.ModelSerializer):

    class Meta:
        model = models.Employee
        fields = '__all__'

class BeatSerializer(serializers.ModelSerializer):

    class Meta:
        model = models.Beat
        fields = '__all__'

class EmployeeBeatSerializer(serializers.ModelSerializer):

    class Meta:
        model = models.EmployeeBeat
        fields = '__all__'
