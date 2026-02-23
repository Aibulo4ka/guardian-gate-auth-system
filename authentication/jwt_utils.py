"""
Утилиты для работы с JWT токенами.
Собственная реализация без использования готовых библиотек DRF.
"""
import jwt
from datetime import datetime, timedelta
from django.conf import settings
from .models import User


class TokenBlacklist:
    """
    Простой черный список токенов для реализации logout.
    В продакшене лучше использовать Redis.
    """
    _blacklist = set()

    @classmethod
    def add(cls, token):
        """Добавить токен в черный список."""
        cls._blacklist.add(token)

    @classmethod
    def is_blacklisted(cls, token):
        """Проверить, находится ли токен в черном списке."""
        return token in cls._blacklist


def create_access_token(user_id):
    """
    Создание JWT токена для пользователя.

    Args:
        user_id: ID пользователя

    Returns:
        str: JWT токен
    """
    payload = {
        'user_id': user_id,
        'exp': datetime.utcnow() + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES),
        'iat': datetime.utcnow(),
    }

    token = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )

    return token


def decode_access_token(token):
    """
    Декодирование и валидация JWT токена.

    Args:
        token: JWT токен

    Returns:
        dict: Payload токена или None если токен невалиден
    """
    # Проверяем, не в черном ли списке токен
    if TokenBlacklist.is_blacklisted(token):
        return None

    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError:
        # Токен истек
        return None
    except jwt.InvalidTokenError:
        # Невалидный токен
        return None


def get_user_from_token(token):
    """
    Получение пользователя из JWT токена.

    Args:
        token: JWT токен

    Returns:
        User: Объект пользователя или None
    """
    payload = decode_access_token(token)
    if not payload:
        return None

    try:
        user = User.objects.get(id=payload['user_id'], is_active=True)
        return user
    except User.DoesNotExist:
        return None


def blacklist_token(token):
    """
    Добавление токена в черный список (для logout).

    Args:
        token: JWT токен
    """
    TokenBlacklist.add(token)
