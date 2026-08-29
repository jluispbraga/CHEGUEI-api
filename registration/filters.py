from django_filters import rest_framework as filters

from core.filters import ICONTAINS, LIKE, BaseFilter
from registration import models


class EnterpriseFilters(BaseFilter):
    name = filters.CharFilter(field_name="name", lookup_expr=ICONTAINS)

    class Meta:
        model = models.Enterprise
        fields = "__all__"


class EmployeeFilters(BaseFilter):
    active = filters.BooleanFilter(field_name="active")
    enrollment = filters.CharFilter(field_name="enrollment", lookup_expr=ICONTAINS)
    user = filters.CharFilter(field_name="user__username", lookup_expr=ICONTAINS)
    user_id = filters.NumberFilter(field_name="user__id")
    enterprise = filters.CharFilter(field_name="enterprise__name", lookup_expr=ICONTAINS)
    registry = filters.CharFilter(field_name="registry", lookup_expr=ICONTAINS)

    class Meta:
        model = models.Employee
        fields = "__all__"


class BeatFilters(BaseFilter):
    type = filters.CharFilter(field_name="type", lookup_expr=LIKE)
    registry = filters.CharFilter(field_name="registry", lookup_expr=ICONTAINS)

    class Meta:
        model = models.Beat
        fields = "__all__"


class EmployeeBeatFilters(BaseFilter):
    date = filters.DateFilter(field_name="date", lookup_expr="exact")
    employee = filters.CharFilter(field_name="employee__user__username", lookup_expr=LIKE)
    beat = filters.CharFilter(field_name="beat", lookup_expr=ICONTAINS)

    class Meta:
        model = models.EmployeeBeat
        fields = "__all__"
