from rest_flex_fields.serializers import FlexFieldsModelSerializer
from django.contrib.auth import models as auth_models
from rest_framework import serializers

from core import models

class SerializerBase(FlexFieldsModelSerializer, serializers.ModelSerializer):
    pass

class UserSerializer(SerializerBase):
    class Meta:
        model = models.User
        fields = '__all__'

class UserGroupSerializer(SerializerBase):
    class Meta:
        model = models.UserGroup
        fields = '__all__'

class GroupSerializer(SerializerBase):
    class Meta:
        model = models.Group
        fields = '__all__'

class PermissionSerializer(SerializerBase):

    class Meta:
        model = auth_models.Permission
        fields = '__all__'
