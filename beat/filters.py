from django_filters import rest_framework as filters

from core.filters import BaseFilter, LIKE, ICONTAINS, EXACT, LTE, GTE
from beat import models


class JourneyFilter(BaseFilter):
    employee = filters.CharFilter(field_name='employee__user__username', lookup_expr=LIKE)
    scale = filters.CharFilter(lookup_expr=ICONTAINS)
    start_time = filters.TimeFilter(lookup_expr=GTE)
    end_time = filters.TimeFilter(lookup_expr=LTE)

    class Meta:
        model = models.Journey
        fields = '__all__'


class JourneyRecordFilter(BaseFilter):
    journey = filters.NumberFilter(field_name='journey_id', lookup_expr=EXACT)
    employee = filters.NumberFilter(field_name='journey__employee__user__username', lookup_expr=LIKE)
    date = filters.DateFromToRangeFilter()

    class Meta:
        model = models.JourneyRecord
        fields = '__all__'
