import django_filters

from .models import Holiday, Journey, JourneyRecord


class JourneyFilter(django_filters.FilterSet):
    is_active = django_filters.BooleanFilter(field_name="is_active")

    class Meta:
        model = Journey
        fields = ["is_active"]


class JourneyRecordFilter(django_filters.FilterSet):
    employee = django_filters.CharFilter(field_name="employee__user__username", lookup_expr="icontains")
    employee_id = django_filters.NumberFilter(field_name="employee_id")
    start_date = django_filters.DateFilter(field_name="date", lookup_expr="gte")
    end_date = django_filters.DateFilter(field_name="date", lookup_expr="lte")
    is_active = django_filters.BooleanFilter(field_name="is_active")

    class Meta:
        model = JourneyRecord
        fields = ["employee", "employee_id", "start_date", "end_date", "date", "is_active"]


class HolidayFilter(django_filters.FilterSet):
    enterprise_id = django_filters.NumberFilter(field_name="enterprise_id")
    start_date = django_filters.DateFilter(field_name="date", lookup_expr="gte")
    end_date = django_filters.DateFilter(field_name="date", lookup_expr="lte")
    is_active = django_filters.BooleanFilter(field_name="is_active")

    class Meta:
        model = Holiday
        fields = ["kind", "enterprise_id", "start_date", "end_date", "is_active"]
