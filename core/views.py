import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth import models as auth_models
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from core import filters, models, serializers
from core.service_account import SERVICE_USERNAME

FIRST_ACCESS_HOURS = 48


class FirstAccessThrottle(AnonRateThrottle):
    scope = "first_access"
    rate = "10/hour"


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

    @action(detail=True, methods=["POST"], permission_classes=[IsAdminUser])
    def first_access_link(self, request, pk=None):
        """Gera o link de primeiro acesso (válido por 48h) e envia por e-mail. O token nunca volta na resposta."""
        user = self.get_object()
        if not user.email:
            return Response({"detail": "O usuário não tem e-mail cadastrado."}, status=status.HTTP_400_BAD_REQUEST)
        raw = secrets.token_urlsafe(32)
        models.FirstAccessToken.objects.filter(user=user, used_at__isnull=True).delete()
        models.FirstAccessToken.objects.create(
            user=user,
            token_hash=hashlib.sha256(raw.encode()).hexdigest(),
            expires_at=timezone.now() + timedelta(hours=FIRST_ACCESS_HOURS),
        )
        base = getattr(settings, "FRONTEND_URL", "https://app.cheguei.agr.br").rstrip("/")
        send_mail(
            "Seu primeiro acesso ao CHEGUEI",
            f"Olá, {user.name}!\n\nDefina sua senha em: {base}/first-access?token={raw}\n\n"
            f"O link vale por {FIRST_ACCESS_HOURS} horas e só pode ser usado uma vez.",
            getattr(settings, "DEFAULT_FROM_EMAIL", None),
            [user.email],
        )
        return Response({"detail": "Link de primeiro acesso enviado por e-mail."}, status=status.HTTP_200_OK)

    @action(
        detail=False,
        methods=["POST"],
        permission_classes=[AllowAny],
        authentication_classes=[],
        throttle_classes=[FirstAccessThrottle],
    )
    def first_access(self, request):
        """Define a senha a partir do token recebido por e-mail (uso único)."""
        raw = str(request.data.get("token") or "")
        password = request.data.get("password") or ""
        record = (
            models.FirstAccessToken.objects.filter(token_hash=hashlib.sha256(raw.encode()).hexdigest())
            .select_related("user")
            .first()
        )
        if record is None or not record.is_valid:
            return Response({"detail": "Link inválido ou expirado."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            validate_password(password, record.user)
        except DjangoValidationError as exc:
            return Response({"password": list(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)
        record.user.set_password(password)
        record.user.save()
        record.used_at = timezone.now()
        record.save(update_fields=["used_at"])
        return Response({"detail": "Senha definida com sucesso."}, status=status.HTTP_200_OK)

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


class LeadRateThrottle(AnonRateThrottle):
    scope = "lead"
    rate = "5/hour"


class LeadCreateView(APIView):
    """POST público da landing page. Somente criação: nada administrativo é exposto aqui."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [LeadRateThrottle]

    def post(self, request):
        serializer = serializers.LeadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Honeypot: bots preenchem o campo oculto; respondemos 201 sem gravar.
        if not serializer.validated_data.get("website"):
            serializer.save()
        return Response({"detail": "Recebemos seu contato. Obrigado!"}, status=status.HTTP_201_CREATED)
