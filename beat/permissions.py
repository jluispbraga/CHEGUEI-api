"""
Quem pode mexer no calendário de dias sem expediente.

- Feriado local (estadual/municipal): só administradores.
- Dia ponte: administradores e membros de grupos ativos com a permissão `beat.manage_bridge_day`.
  Quem tem essa permissão também escolhe quais outros grupos a recebem.
"""

from django.contrib.auth.models import Permission

BRIDGE_DAY_APP_LABEL = "beat"
BRIDGE_DAY_CODENAME = "manage_bridge_day"


def is_admin(user) -> bool:
    return bool(user and user.is_authenticated and (user.is_staff or user.is_superuser))


def bridge_day_permission() -> Permission:
    return Permission.objects.get(content_type__app_label=BRIDGE_DAY_APP_LABEL, codename=BRIDGE_DAY_CODENAME)


def can_manage_bridge_days(user) -> bool:
    """Admin, ou membro de um grupo *ativo* com a permissão (grupo desativado não concede nada)."""
    if is_admin(user):
        return True
    if not (user and user.is_authenticated):
        return False
    return Permission.objects.filter(
        content_type__app_label=BRIDGE_DAY_APP_LABEL,
        codename=BRIDGE_DAY_CODENAME,
        group__user=user,
        group__is_active=True,
    ).exists()


def can_write_holiday_kind(user, kind) -> bool:
    from beat.models import Holiday

    return can_manage_bridge_days(user) if kind == Holiday.KindChoices.BRIDGE else is_admin(user)
