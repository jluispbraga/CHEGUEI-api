from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from registration import filters, models, serializers


class EnterpriseView(viewsets.ModelViewSet):
    queryset = models.Enterprise.objects.all()
    serializer_class = serializers.EnterpriseSerializer
    filterset_class = filters.EnterpriseFilters
    search_fields = ("name", "legal_name", "cnpj")
    ordering_fields = "__all__"
    ordering = ("-id",)


class EmployeeView(viewsets.ModelViewSet):
    queryset = models.Employee.objects.all()
    serializer_class = serializers.EmployeeSerializer
    filterset_class = filters.EmployeeFilters
    search_fields = ("user__name", "user__username", "enrollment", "cpf", "role", "enterprise__name")
    ordering_fields = "__all__"
    ordering = ("-id",)

    queryset = queryset.prefetch_related("user", "enterprise")
    permit_list_expands = ["user", "enterprise"]

    @action(detail=False, methods=["post"], permission_classes=[AllowAny])
    def login(self, request):
        from django.contrib.auth import authenticate

        username = request.data.get("username")
        password = request.data.get("password")
        user = authenticate(username=username, password=password)
        if user is not None:
            employee = models.Employee.objects.filter(user=user, active=True).first()
            if employee:
                from rest_framework.authtoken.models import Token

                token, _ = Token.objects.get_or_create(user=user)
                serializer = self.get_serializer(employee)
                data = serializer.data
                # Só o necessário para o app exibir quem está logado (sem dados biométricos do usuário)
                data["user"] = {"id": user.id, "username": user.username, "name": user.name}
                data["enterprise"] = {"id": employee.enterprise_id, "name": employee.enterprise.name}
                data["token"] = token.key
                return Response(data)
            return Response({"error": "Funcionário não encontrado ou inativo."}, status=status.HTTP_404_NOT_FOUND)
        return Response({"error": "Credenciais inválidas."}, status=status.HTTP_401_UNAUTHORIZED)


class BeatView(viewsets.ModelViewSet):
    queryset = models.Beat.objects.all()
    serializer_class = serializers.BeatSerializer
    filterset_class = filters.BeatFilters
    ordering_fields = "__all__"
    ordering = ("-id",)


class EmployeeBeatView(viewsets.ModelViewSet):
    queryset = models.EmployeeBeat.objects.all()
    serializer_class = serializers.EmployeeBeatSerializer
    filterset_class = filters.EmployeeBeatFilters
    ordering_fields = "__all__"
    ordering = ("-id",)

    permit_list_expands = ["beat"]
