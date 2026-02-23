"""
DRF Authentication класс для интеграции с нашей JWT системой.
Этот класс нужен чтобы DRF не перезаписывал request.user.
"""
from rest_framework import authentication
from .jwt_utils import get_user_from_token


class JWTAuthentication(authentication.BaseAuthentication):
    """
    Кастомный authentication класс для Django REST Framework.
    Извлекает пользователя из JWT токена в заголовке Authorization.
    """

    def authenticate(self, request):
        """
        Аутентификация на основе JWT токена.

        Returns:
            tuple: (user, token) если аутентификация успешна
            None: если токен не предоставлен (не ошибка, просто нет аутентификации)
        """
        auth_header = request.headers.get('Authorization', '')

        if not auth_header.startswith('Bearer '):
            # Токен не предоставлен - это нормально для публичных эндпоинтов
            return None

        token = auth_header.split(' ')[1]
        user = get_user_from_token(token)

        if not user:
            # Токен невалиден
            return None

        # Возвращаем кортеж (user, auth) - это стандарт DRF
        return (user, token)
