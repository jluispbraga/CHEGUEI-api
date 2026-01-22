from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import AbstractUser, PermissionsMixin, Group
from django.db import models
from django.db.models.signals import post_migrate
from django.dispatch import receiver

from core import manager

import datetime

@receiver(post_migrate)
def create_default_user(sender, **kwargs):
    if not User.objects.filter(username="admin").exists():
        User.objects.create(
            name="Administrador",
            username="admin",
            email="admin@example.com",
            password=make_password("123456"),
            is_superuser=True,
            is_staff=True,
        )

class BaseModel(models.Model):

    id = models.AutoField(
        db_column='id',
        primary_key=True,
    )
    created_at = models.DateTimeField(
        db_column='created_at',
        auto_now_add=True
    )
    updated_at = models.DateTimeField(
        db_column='updated_at',
        auto_now_add=True
    )

    class Meta:
        abstract = True
        managed = True
        default_permissions = ('add', 'change', 'delete', 'view')

class User(AbstractUser, PermissionsMixin, BaseModel):
    first_name = None
    last_name = None

    name = models.CharField(
        db_column='name',
        max_length=255,
        null=False,
    )
    username = models.CharField(
        db_column='username',
        max_length=255,
        unique=True,
        null=False,
    )
    email = models.CharField(
        db_column='email',
        max_length=255,
        unique=True,
        null=False,
    )
    password = models.CharField(
        db_column='password',
        max_length=255,
        null=False,
    )

    # Campos legados - manter para compatibilidade durante migração
    face_images = models.ImageField(
        upload_to='known_faces',
        null=True,
        blank=True
    )

    face_encodings = models.JSONField(
        null=True,
        blank=True
    )

    groups = models.ManyToManyField(
        Group,
        through='UserGroup',
        blank=True,
        related_name='user_set',
        related_query_name="user",
    )

    objects = manager.UserManager()

    def save(self, *args, **kwargs):
        if not self.password:
            day = datetime.date.today().day
            month = datetime.date.today().month
            self.password = make_password(f'{self.name}#{day}{month}')
        else:
            if not self.password.startswith("pbkdf2_"):
                self.password = make_password(self.password)
        super().save(*args, **kwargs)

    class Meta:
        managed = True
        db_table = 'users'

def user_face_image_upload_to(instance, filename):
    """Gera caminho dinâmico para upload: known_faces/user_{id}/filename"""
    return f'known_faces/user_{instance.user_id}/{filename}'


class UserFaceImage(BaseModel):
    """Modelo para armazenar múltiplas imagens faciais de um usuário"""
    user = models.ForeignKey(
        'core.User',
        on_delete=models.CASCADE,
        db_column='user_id',
        related_name='user_face_images',
        verbose_name='Usuário'
    )
    image = models.ImageField(
        upload_to=user_face_image_upload_to,
        null=False,
        blank=False,
        verbose_name='Imagem'
    )
    face_encoding = models.JSONField(
        null=True,
        blank=True,
        verbose_name='Encoding Facial'
    )
    is_primary = models.BooleanField(
        default=False,
        verbose_name='Imagem Principal',
        db_index=True
    )
    order = models.IntegerField(
        default=0,
        verbose_name='Ordem'
    )

    class Meta:
        managed = True
        db_table = 'user_face_images'
        verbose_name = 'Imagem Facial do Usuário'
        verbose_name_plural = 'Imagens Faciais dos Usuários'
        ordering = ['order', '-created_at']
        indexes = [
            models.Index(fields=['user', 'is_primary']),
            models.Index(fields=['user', 'order']),
        ]
        constraints = [
            # Garante que apenas uma imagem seja primária por usuário
            models.UniqueConstraint(
                fields=['user'],
                condition=models.Q(is_primary=True),
                name='unique_primary_face_image_per_user'
            )
        ]

    def __str__(self):
        return f"{self.user.name} - Imagem {self.id}"

    def save(self, *args, **kwargs):
        # Se esta imagem está sendo marcada como primária, 
        # remove a marcação de outras imagens do mesmo usuário
        if self.is_primary:
            UserFaceImage.objects.filter(
                user=self.user,
                is_primary=True
            ).exclude(pk=self.pk).update(is_primary=False)
        super().save(*args, **kwargs)


class UserGroup(models.Model):
    id = models.BigAutoField(
        db_column='id',
        primary_key=True
    )
    user = models.ForeignKey(
        'core.User',
        on_delete=models.DO_NOTHING,
        db_column='id_user',
        related_name='user_groups',
    )
    group = models.ForeignKey(
        Group,
        on_delete=models.DO_NOTHING,
        db_column='id_group',
        related_name='user_groups',
    )

    class Meta:
        managed = True
        db_table = 'user_groups'