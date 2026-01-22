from django.contrib.auth import authenticate, login, models as auth_models
from django.contrib.auth.hashers import make_password
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from core import models, serializers, filters

class UserView(viewsets.ModelViewSet):
    queryset = models.User.objects.all()
    serializer_class = serializers.UserSerializer
    filterset_class = filters.UserFilters
    ordering_fields = '__all__'
    ordering = ('-id',)

    @action(detail=False, methods=['POST'])
    def login(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return Response(serializers.UserSerializer(user).data, status=status.HTTP_200_OK)
        return Response('Usuario não encontrado', status=status.HTTP_400_BAD_REQUEST)

    def create(self, request, *args, **kwargs):
        if 'password' in request.data:
            request.data['password'] = make_password(request.data.get('password'))
        user = super().create(request, *args, **kwargs)
        return Response(user, status=status.HTTP_200_OK)


class UserGroupView(viewsets.ModelViewSet):
    queryset = models.UserGroup.objects.all()
    serializer_class = serializers.UserGroupSerializer
    filterset_class = filters.UserGroupFilters
    ordering_fields = '__all__'
    ordering = ('-id',)


class GroupView(viewsets.ModelViewSet):
    queryset = auth_models.Group.objects.all()
    serializer_class = serializers.GroupSerializer
    filterset_class = filters.GroupFilters
    ordering_fields = '__all__'
    ordering = ('-id',)


class PermissionView(viewsets.ModelViewSet):
    queryset = auth_models.Permission.objects.all()
    serializer_class = serializers.PermissionSerializer
    filterset_class = filters.PermissionFilters
    ordering_fields = '__all__'
    ordering = ('-id',)

    @action(detail=False, methods=['POST'])
    def associate_group(self, request):
        try:
            permission = auth_models.Permission.objects.get(id=request.data.get('permission_id'))
            group = auth_models.Group.objects.get(id=request.data.get('group_id'))
            group.permissions.add(permission)
            return Response(status=status.HTTP_200_OK)
        except Exception as e:
            return Response(str(e), status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['POST'])
    def disassociate_group(self, request):
        try:
            permission = auth_models.Permission.objects.get(id=request.data.get('permission_id'))
            group = auth_models.Group.objects.get(id=request.data.get('group_id'))
            group.permissions.remove(permission)
            return Response(status=status.HTTP_200_OK)
        except Exception as e:
            return Response(str(e), status=status.HTTP_400_BAD_REQUEST)


class UserFaceImageView(viewsets.ModelViewSet):
    queryset = models.UserFaceImage.objects.all()
    serializer_class = serializers.UserFaceImageSerializer
    filterset_class = filters.UserFaceImageFilters
    ordering_fields = '__all__'
    ordering = ('-created_at',)