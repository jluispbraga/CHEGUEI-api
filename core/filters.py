from django.contrib.auth import models as auth_models
from django_filters import rest_framework as filters

from core import models

ICONTAINS = 'icontains'
LIKE = 'like'
EQUALS = 'equals'
EXACT = 'exact'
GTE = 'gte'
LTE = 'lte'

class BaseFilter(filters.FilterSet):
    limit = filters.NumberFilter(field_name='limit', lookup_expr=EQUALS)
    offset = filters.NumberFilter(field_name='offset', lookup_expr=EQUALS)

class UserFilters(filters.FilterSet):
    name = filters.CharFilter(field_name='name', lookup_expr=ICONTAINS)
    username = filters.CharFilter(field_name='username', lookup_expr=ICONTAINS)
    email = filters.CharFilter(field_name='email', lookup_expr=ICONTAINS)
    is_active = filters.BooleanFilter(field_name='is_active')
    is_staff = filters.BooleanFilter(field_name='is_staff')
    has_face_encodings = filters.BooleanFilter(method='filter_has_face_encodings')

    def filter_has_face_encodings(self, queryset, name, value):
        if value:
            return queryset.exclude(face_encodings__isnull=True)
        else:
            return queryset.filter(face_encodings__isnull=True)

    class Meta:
        model = models.User
        fields = ['name', 'username', 'email', 'is_active', 'is_staff', 'has_face_encodings']

class UserGroupFilters(filters.FilterSet):
    group = filters.CharFilter(field_name='group__name', lookup_expr=LIKE)

    class Meta:
        model = models.UserGroup
        fields = ['group']

class GroupFilters(filters.FilterSet):
    name = filters.CharFilter(field_name='name', lookup_expr=ICONTAINS)

    class Meta:
        model = models.Group
        fields = '__all__'

class PermissionFilters(BaseFilter):
    name = filters.CharFilter(field_name='name', lookup_expr=ICONTAINS)

    class Meta:
        model = auth_models.Permission
        fields = '__all__'


class UserFaceImageFilters(BaseFilter):
    user = filters.NumberFilter(field_name='user_id', lookup_expr=EXACT)
    is_primary = filters.BooleanFilter(field_name='is_primary')

    class Meta:
        model = models.UserFaceImage
        fields = ['user', 'is_primary']