"""Conta de serviço do terminal de reconhecimento facial.

Criada automaticamente depois do `migrate` (primeira subida do sistema). Não tem senha utilizável,
só autentica por token, e fica escondida de todas as listagens, buscas e telas da API.
"""

import os

from django.contrib.auth.hashers import make_password
from rest_framework.authtoken.models import Token

from core.models import User

SERVICE_USERNAME = "hardware_terminal"
TOKEN_MAX_LENGTH = 40  # tamanho da chave do token do DRF


def ensure_service_account():
    """Cria a conta (se não existir) e garante o token. Usa HARDWARE_SERVICE_TOKEN, se definido, como chave."""
    user, _ = User.objects.get_or_create(
        username=SERVICE_USERNAME,
        defaults={"name": "Terminal", "email": "terminal@cheguei.local"},
    )
    # User.save() re-hasheia a senha (e criaria uma senha padrão derivada do nome), então o
    # marcador de senha inutilizável é gravado direto no banco, sem passar pelo save().
    User.objects.filter(pk=user.pk).update(password=make_password(None))
    user.refresh_from_db()

    wanted = os.environ.get("HARDWARE_SERVICE_TOKEN", "").strip()
    if wanted and len(wanted) <= TOKEN_MAX_LENGTH:
        if not Token.objects.filter(key=wanted, user=user).exists():
            Token.objects.filter(user=user).delete()
            Token.objects.create(user=user, key=wanted)
    else:
        Token.objects.get_or_create(user=user)
    return user
