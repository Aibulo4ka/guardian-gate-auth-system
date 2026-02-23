"""
Простой CORS Middleware для разработки.
Позволяет делать запросы из браузера к API.
"""


class CorsMiddleware:
    """Middleware для добавления CORS заголовков."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Обрабатываем preflight запросы
        if request.method == 'OPTIONS':
            response = self._create_cors_response()
        else:
            response = self.get_response(request)
            self._add_cors_headers(response)

        return response

    def _add_cors_headers(self, response):
        """Добавляем CORS заголовки к ответу."""
        response['Access-Control-Allow-Origin'] = '*'
        response['Access-Control-Allow-Methods'] = 'GET, POST, PUT, PATCH, DELETE, OPTIONS'
        response['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
        response['Access-Control-Max-Age'] = '3600'
        return response

    def _create_cors_response(self):
        """Создаем ответ для preflight запроса."""
        from django.http import HttpResponse
        response = HttpResponse()
        self._add_cors_headers(response)
        return response
