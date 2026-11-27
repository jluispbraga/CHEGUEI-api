import base64

from django.contrib.auth import models as auth_models
from rest_flex_fields.serializers import FlexFieldsModelSerializer
from rest_framework import serializers

from core import models


class SerializerBase(FlexFieldsModelSerializer, serializers.ModelSerializer):
    pass


class Base64ImageField(serializers.Field):
    def to_internal_value(self, data):
        if data is None:
            return None
        if isinstance(data, bytes):
            return data
        if isinstance(data, str):
            try:
                return base64.b64decode(data)
            except Exception as e:
                raise serializers.ValidationError(
                    "face_images: valor inválido em base64. Envie a imagem em base64."
                ) from e
        raise serializers.ValidationError("face_images: esperado string base64 ou null.")

    def to_representation(self, value):
        try:
            if isinstance(value, (bytes, bytearray)):
                return base64.b64encode(bytes(value)).decode("ascii")
            if hasattr(value, "tobytes"):
                return base64.b64encode(value.tobytes()).decode("ascii")
            if isinstance(value, str):
                return value
            return None
        except Exception:
            return None


class UserSerializer(SerializerBase):
    PRIVILEGED_FIELDS = ("is_superuser", "is_staff", "user_permissions")

    face_images = Base64ImageField(required=False, allow_null=True)
    password = serializers.CharField(write_only=True, required=False)

    def get_fields(self):
        fields = super().get_fields()
        if not self._is_admin_request():
            for name in self.PRIVILEGED_FIELDS:
                if name in fields:
                    fields[name].read_only = True
        return fields

    def _is_admin_request(self):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        return bool(user and user.is_authenticated and (user.is_staff or user.is_superuser))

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
            "password",
            "face_images",
            "face_encodings",
            "user_permissions",
            "groups",
        ]


class UserGroupSerializer(SerializerBase):
    class Meta:
        model = models.UserGroup
        fields = "__all__"


class GroupSerializer(SerializerBase):
    class Meta:
        model = models.Group
        fields = "__all__"


class PermissionSerializer(SerializerBase):
    class Meta:
        model = auth_models.Permission
        fields = "__all__"


class LeadSerializer(serializers.ModelSerializer):
    """Entrada pública da landing page: consentimento LGPD obrigatório e honeypot anti-spam."""

    consent = serializers.BooleanField(write_only=True)
    website = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = models.Lead
        fields = ("name", "email", "company", "message", "consent", "website")

    def validate_consent(self, value):
        if value is not True:
            raise serializers.ValidationError("É necessário aceitar a Política de Privacidade.")
        return value

    def create(self, validated_data):
        validated_data.pop("consent", None)
        validated_data.pop("website", None)
        return models.Lead.objects.create(**validated_data)
