from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import AbstractUser, PermissionsMixin, Group
from django.db import models
from django.db.models.signals import post_migrate
from django.dispatch import receiver

from core import manager

import datetime

Group.add_to_class(
    'is_active',
    models.BooleanField(
        db_column='is_active',
        default=True,
        null=False
    )
)

if not hasattr(Group, 'is_active'):
    Group.add_to_class(
        'is_active',
        models.BooleanField(
            db_column='is_active',
            default=True,
            null=False
        )
    )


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
    is_active = models.BooleanField(
        db_column='is_active',
        default=True,
        null=False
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

    face_images = models.BinaryField(
        db_column='bl_face_images',
        null=True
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
        if self.password:
            try:
                from django.contrib.auth.hashers import identify_hasher
                identify_hasher(self.password)
            except ValueError:
                self.set_password(self.password)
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