from django.contrib.auth import authenticate, login, logout
from django.contrib.auth import models as auth_models
from rest_framework import status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response

from core import filters, models, serializers
from core.service_account import SERVICE_USERNAME


class UserView(viewsets.ModelViewSet):
    queryset = models.User.objects.all()

    def get_queryset(self):
        # A conta de serviço do terminal nunca aparece em listagem, busca ou detalhe.
        return super().get_queryset().exclude(username=SERVICE_USERNAME)

    serializer_class = serializers.UserSerializer
    filterset_class = filters.UserFilters
    search_fields = ("name", "username", "email")
    ordering_fields = "__all__"
    ordering = ("-id",)

    @action(detail=False, methods=["POST"], permission_classes=[AllowAny])
    def login(self, request):
        username = request.data.get("username")
        password = request.data.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            token, _ = Token.objects.get_or_create(user=user)
            data = serializers.UserSerializer(user).data
            data["token"] = token.key
            return Response(data, status=status.HTTP_200_OK)
        return Response("Usuario não encontrado", status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=["POST"])
    def logout(self, request):
        if request.user.is_authenticated:
            Token.objects.filter(user=request.user).delete()
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)


class UserGroupView(viewsets.ModelViewSet):
    queryset = models.UserGroup.objects.all()
    serializer_class = serializers.UserGroupSerializer
    filterset_class = filters.UserGroupFilters
    ordering_fields = "__all__"
    ordering = ("-id",)


class GroupView(viewsets.ModelViewSet):
    queryset = models.Group.objects.all()
    serializer_class = serializers.GroupSerializer
    filterset_class = filters.GroupFilters
    search_fields = ("name",)
    ordering_fields = "__all__"
    ordering = ("-id",)


class PermissionView(viewsets.ModelViewSet):
    queryset = auth_models.Permission.objects.all()
    serializer_class = serializers.PermissionSerializer
    filterset_class = filters.PermissionFilters
    ordering_fields = "__all__"
    ordering = ("-id",)

    # Conceder permissão a grupo é ação de administrador (senão qualquer usuário se daria qualquer permissão)
    @action(detail=False, methods=["GET"], permission_classes=[IsAdminUser])
    def grouped(self, request):
        """Permissões agrupadas por área: matriz Área x Ver/Criar/Editar/Desativar."""
        verbs = {"view": "view", "add": "add", "change": "change", "delete": "delete"}
        areas = {}
        for perm in auth_models.Permission.objects.select_related("content_type").order_by(
            "content_type__app_label", "content_type__model"
        ):
            verb = perm.codename.split("_", 1)[0]
            if verb not in verbs:
                continue
            key = f"{perm.content_type.app_label}.{perm.content_type.model}"
            area = areas.setdefault(key, {"area": key, "label": perm.content_type.name.capitalize(), "permissions": {}})
            area["permissions"][verb] = perm.id
        return Response(list(areas.values()))

    @action(detail=False, methods=["POST"], permission_classes=[IsAdminUser])
    def associate_group(self, request):
        try:
            permission = auth_models.Permission.objects.get(id=request.data.get("permission_id"))
            group = auth_models.Group.objects.get(id=request.data.get("group_id"))
            group.permissions.add(permission)
            return Response(status=status.HTTP_200_OK)
        except Exception as e:
            return Response(str(e), status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=["POST"], permission_classes=[IsAdminUser])
    def disassociate_group(self, request):
        try:
            permission = auth_models.Permission.objects.get(id=request.data.get("permission_id"))
            group = auth_models.Group.objects.get(id=request.data.get("group_id"))
            group.permissions.remove(permission)
            return Response(status=status.HTTP_200_OK)
        except Exception as e:
            return Response(str(e), status=status.HTTP_400_BAD_REQUEST)
