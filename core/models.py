from django.contrib.auth.models import AbstractUser, PermissionsMixin, Group
from django.db import models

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
        unique=True,
        null=False,
    )
    groups = models.ManyToManyField(
        Group,
        through='UserGroup',
        blank=True,
        related_name='user_set',
        related_query_name="user",
    )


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