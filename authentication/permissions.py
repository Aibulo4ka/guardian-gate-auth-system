"""
Система проверки прав доступа (авторизации).
Собственная реализация без использования готовых permissions DRF.
"""
from rest_framework.response import Response
from rest_framework import status
from functools import wraps
from .models import AccessRule


def require_authentication(view_func):
    """
    Декоратор для проверки аутентификации.
    Возвращает 401 если пользователь не залогинен.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not hasattr(request, 'user') or request.user is None:
            return Response(
                {'error': 'Требуется аутентификация. Предоставьте валидный токен.'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        return view_func(request, *args, **kwargs)
    return wrapper


def require_permission(business_element_code, action):
    """
    Декоратор для проверки прав доступа к ресурсу.

    Args:
        business_element_code: код бизнес-элемента (например 'users', 'products')
        action: действие ('read', 'read_all', 'create', 'update', 'update_all', 'delete', 'delete_all')

    Возвращает:
        403 если у пользователя нет прав
        401 если пользователь не аутентифицирован
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            # Проверяем аутентификацию
            if not hasattr(request, 'user') or request.user is None:
                return Response(
                    {'error': 'Требуется аутентификация'},
                    status=status.HTTP_401_UNAUTHORIZED
                )

            # Проверяем права доступа
            if not has_permission(request.user, business_element_code, action, kwargs.get('owner_id')):
                return Response(
                    {'error': 'Доступ запрещен. У вас нет прав для этого действия.'},
                    status=status.HTTP_403_FORBIDDEN
                )

            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def has_permission(user, business_element_code, action, owner_id=None):
    """
    Проверка прав доступа пользователя к ресурсу.

    Args:
        user: объект пользователя
        business_element_code: код бизнес-элемента
        action: действие (read, create, update, delete, read_all, update_all, delete_all)
        owner_id: ID владельца ресурса (для проверки 'своих' объектов)

    Returns:
        bool: True если есть доступ, False если нет
    """
    if not user or not user.role:
        return False

    try:
        # Получаем правило доступа для роли пользователя и бизнес-элемента
        access_rule = AccessRule.objects.get(
            role=user.role,
            business_element__code=business_element_code
        )
    except AccessRule.DoesNotExist:
        # Если правило не найдено, доступа нет
        return False

    # Проверяем конкретное разрешение
    permission_field = f"{action}_permission"

    if not hasattr(access_rule, permission_field):
        return False

    has_access = getattr(access_rule, permission_field)

    # Для действий без _all проверяем, является ли пользователь владельцем
    if action in ['read', 'update', 'delete'] and owner_id:
        # Если у пользователя есть _all разрешение, даем доступ
        all_permission_field = f"{action}_all_permission"
        if hasattr(access_rule, all_permission_field):
            has_all_access = getattr(access_rule, all_permission_field)
            if has_all_access:
                return True

        # Иначе проверяем, является ли пользователь владельцем
        if has_access and owner_id == user.id:
            return True
        return False

    return has_access


def is_admin(user):
    """
    Проверка, является ли пользователь администратором.

    Args:
        user: объект пользователя

    Returns:
        bool: True если админ, False если нет
    """
    if not user or not user.role:
        return False
    return user.role.name == 'admin'


def require_admin(view_func):
    """
    Декоратор для проверки, что пользователь - администратор.
    Используется для защиты админских эндпоинтов.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not hasattr(request, 'user') or request.user is None:
            return Response(
                {'error': 'Требуется аутентификация'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not is_admin(request.user):
            return Response(
                {'error': 'Доступ запрещен. Требуются права администратора.'},
                status=status.HTTP_403_FORBIDDEN
            )

        return view_func(request, *args, **kwargs)
    return wrapper
