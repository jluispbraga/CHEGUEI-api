import django_filters

from .models import Journey, JourneyRecord


class JourneyFilter(django_filters.FilterSet):
    is_active = django_filters.BooleanFilter(field_name="is_active")

    class Meta:
        model = Journey
        fields = ["is_active"]


class JourneyRecordFilter(django_filters.FilterSet):
    employee = django_filters.CharFilter(field_name="employee__user__username", lookup_expr="icontains")
    is_active = django_filters.BooleanFilter(field_name="is_active")

    class Meta:
        model = JourneyRecord
        fields = ["employee", "date", "is_active"]
