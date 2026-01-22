from rest_flex_fields.serializers import FlexFieldsModelSerializer
from django.contrib.auth import models as auth_models
from rest_framework import serializers

from core import models

class SerializerBase(FlexFieldsModelSerializer, serializers.ModelSerializer):
    pass


class UserFaceImageSerializer(SerializerBase):
    class Meta:
        model = models.UserFaceImage
        fields = '__all__'


class UserSerializer(SerializerBase):
    class Meta:
        model = models.User
        fields = [
            "id",
			"last_login",
			"is_superuser",
			"is_staff",
			"is_active",
			"date_joined",
			"created_at",
			"updated_at",
			"name",
			"username",
			"email",
			"face_images",
			"face_encodings",
			"user_permissions",
			"groups"
            ]

    expandable_fields = {
        'user_face_images': (UserFaceImageSerializer, {'many': True}),
    }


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