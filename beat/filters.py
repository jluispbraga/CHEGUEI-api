import django_filters

from .models import JourneyRecord


class JourneyRecordFilter(django_filters.FilterSet):
    employee = django_filters.CharFilter(field_name="employee__user__username", lookup_expr="icontains")

    class Meta:
        model = JourneyRecord
        fields = ["employee", "date"]
