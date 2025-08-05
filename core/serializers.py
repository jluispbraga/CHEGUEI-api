from django.contrib.auth import models as auth_models
from rest_framework import serializers

from core import models


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.User
        fields = '__all__'


class UserGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.UserGroup
        fields = '__all__'

class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Group
        fields = '__all__'

class PermissionSerializer(serializers.ModelSerializer):

    class Meta:
        model = auth_models.Permission
        fields = '__all__'
