"""
Кастомный middleware для автоматической аутентификации через JWT.
Извлекает токен из заголовка Authorization и устанавливает request.user.
"""
from .jwt_utils import get_user_from_token


class JWTAuthenticationMiddleware:
    """
    Middleware для аутентификации пользователя через JWT токен.
    Проверяет заголовок Authorization: Bearer <token>
    и устанавливает request.user перед обработкой запроса.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Извлекаем токен из заголовка Authorization
        auth_header = request.headers.get('Authorization', '')

        if auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
            user = get_user_from_token(token)

            if user:
                # Устанавливаем пользователя в request
                request.user = user
                request.auth_token = token
            else:
                # Токен невалиден или пользователь не найден
                request.user = None
                request.auth_token = None
        else:
            # Токен не предоставлен
            request.user = None
            request.auth_token = None

        response = self.get_response(request)
        return response
