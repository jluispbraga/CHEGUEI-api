import operator
import re
from datetime import date
from functools import reduce

from django.db.models import Q
from rest_framework.filters import SearchFilter

DATE_TERM = re.compile(r"^(\d{1,2})/(\d{1,2})(?:/(\d{4}))?$")
MAX_PK_DIGITS = 9


class GlobalSearchFilter(SearchFilter):
    """
    Busca global das listagens (?search=...).

    Além do `icontains` nos `search_fields` da view (comportamento do DRF), cada termo
    também casa o No. do registro (id exato) quando numérico e os `search_date_fields`
    da view quando no formato dd/mm ou dd/mm/aaaa. Termos diferentes são combinados com AND.
    """

    def filter_queryset(self, request, queryset, view):
        search_fields = self.get_search_fields(view, request) or []
        date_fields = getattr(view, "search_date_fields", [])
        terms = self.get_search_terms(request)
        if not terms or not (search_fields or date_fields):
            return queryset

        lookups = [self.construct_search(str(field), queryset) for field in search_fields]
        conditions = []
        for term in terms:
            term_q = reduce(operator.or_, (Q(**{lookup: term}) for lookup in lookups), Q())
            if term.isdigit() and len(term) <= MAX_PK_DIGITS:
                term_q |= Q(pk=int(term))
            term_q |= self.date_condition(term, date_fields)
            if not term_q:
                return queryset.none()
            conditions.append(term_q)

        queryset = queryset.filter(reduce(operator.and_, conditions))
        if self.must_call_distinct(queryset, search_fields):
            queryset = queryset.distinct()
        return queryset

    @staticmethod
    def date_condition(term, date_fields):
        match = DATE_TERM.match(term)
        if not match:
            return Q()
        day, month, year = (int(group) if group else None for group in match.groups())
        condition = Q()
        for field in date_fields:
            if year is None:
                condition |= Q(**{f"{field}__day": day, f"{field}__month": month})
                continue
            try:
                condition |= Q(**{field: date(year, month, day)})
            except ValueError:
                continue
        return condition
