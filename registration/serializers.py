from core import serializers
from registration import models


class EnterpriseSerializer(serializers.SerializerBase):
    class Meta:
        model = models.Enterprise
        fields = '__all__'


class EmployeeSerializer(serializers.SerializerBase):
    USER_FIELDS = {'name', 'username', 'email', 'password', 'face_images', 'face_encodings'}

    class Meta:
        model = models.Employee
        fields = '__all__'

    expandable_fields = {
        'user': serializers.UserSerializer,
        'enterprise': EnterpriseSerializer
    }

    USER_FIELDS = {'name', 'username', 'email', 'password', 'face_images', 'face_encodings'}

    def to_internal_value(self, data):
        user_data = {}
        if isinstance(data, dict):
            data = data.copy() if hasattr(data, 'copy') else dict(data)
            if 'user' in data and isinstance(data['user'], dict):
                user_data.update(data.pop('user'))

            for field in self.USER_FIELDS:
                if field in data:
                    user_data[field] = data.pop(field)

        ret = super().to_internal_value(data)
        if user_data:
            ret['_user_data'] = user_data
        return ret

    def update(self, instance, validated_data):
        user_data = validated_data.pop('_user_data', None)

        if user_data and instance.user:
            user_serializer = serializers.UserSerializer(instance.user, data=user_data, partial=True)
            user_serializer.is_valid(raise_exception=True)
            user_serializer.save()

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance

    def create(self, validated_data):
        user_data = validated_data.pop('_user_data', None)
        if user_data and 'user' not in validated_data:
            user_serializer = serializers.UserSerializer(data=user_data)
            user_serializer.is_valid(raise_exception=True)
            user = user_serializer.save()
            validated_data['user'] = user

        return super().create(validated_data)


    def to_internal_value(self, data):
        user_data = {}
        if isinstance(data, dict):
            data = data.copy() if hasattr(data, 'copy') else dict(data)
            if 'user' in data:
                val = data.pop('user')
                if isinstance(val, dict):
                    user_data.update(val)
                elif val is not None:
                    data['user'] = val

            for field in self.USER_FIELDS:
                if field in data:
                    user_data[field] = data.pop(field)

        ret = super().to_internal_value(data)
        if user_data:
            ret['_user_data'] = user_data
        return ret

    def update(self, instance, validated_data):
        user_data = validated_data.pop('_user_data', None)

        if user_data and instance.user:
            user_serializer = serializers.UserSerializer(instance.user, data=user_data, partial=True)
            user_serializer.is_valid(raise_exception=True)
            user_serializer.save()

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance

    def create(self, validated_data):
        user_data = validated_data.pop('_user_data', None)
        if user_data and 'user' not in validated_data:
            user_serializer = serializers.UserSerializer(data=user_data)
            user_serializer.is_valid(raise_exception=True)
            user = user_serializer.save()
            validated_data['user'] = user

        return super().create(validated_data)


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
