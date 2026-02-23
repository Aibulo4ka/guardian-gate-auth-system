"""
API Views для системы аутентификации и авторизации.
"""
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_exempt

from .models import User, Role, BusinessElement, AccessRule
from .serializers import (
    UserRegistrationSerializer,
    UserLoginSerializer,
    UserSerializer,
    UserUpdateSerializer,
    RoleSerializer,
    BusinessElementSerializer,
    AccessRuleSerializer
)
from .jwt_utils import create_access_token, blacklist_token
from .permissions import require_authentication, require_admin


@api_view(['POST'])
def register(request):
    """
    Регистрация нового пользователя.

    POST /api/auth/register/
    {
        "email": "user@example.com",
        "password": "password123",
        "password_confirm": "password123",
        "first_name": "Иван",
        "last_name": "Иванов",
        "middle_name": "Иванович"
    }
    """
    serializer = UserRegistrationSerializer(data=request.data)

    if serializer.is_valid():
        user = serializer.save()
        token = create_access_token(user.id)

        return Response({
            'message': 'Пользователь успешно зарегистрирован',
            'user': UserSerializer(user).data,
            'token': token
        }, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def login(request):
    """
    Вход пользователя в систему.

    POST /api/auth/login/
    {
        "email": "user@example.com",
        "password": "password123"
    }
    """
    serializer = UserLoginSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    email = serializer.validated_data['email']
    password = serializer.validated_data['password']

    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        return Response(
            {'error': 'Неверный email или пароль'},
            status=status.HTTP_401_UNAUTHORIZED
        )

    # Проверяем, активен ли пользователь
    if not user.is_active:
        return Response(
            {'error': 'Аккаунт деактивирован'},
            status=status.HTTP_403_FORBIDDEN
        )

    # Проверяем пароль
    if not user.check_password(password):
        return Response(
            {'error': 'Неверный email или пароль'},
            status=status.HTTP_401_UNAUTHORIZED
        )

    # Создаем токен
    token = create_access_token(user.id)

    return Response({
        'message': 'Успешный вход в систему',
        'user': UserSerializer(user).data,
        'token': token
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@require_authentication
def logout(request):
    """
    Выход пользователя из системы.
    Требуется аутентификация.

    POST /api/auth/logout/
    Header: Authorization: Bearer <token>
    """
    # Добавляем токен в черный список
    if hasattr(request, 'auth_token') and request.auth_token:
        blacklist_token(request.auth_token)

    return Response({
        'message': 'Успешный выход из системы'
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@require_authentication
def profile(request):
    """
    Получение информации о текущем пользователе.
    Требуется аутентификация.

    GET /api/auth/profile/
    Header: Authorization: Bearer <token>
    """
    serializer = UserSerializer(request.user)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['PUT', 'PATCH'])
@require_authentication
def update_profile(request):
    """
    Обновление профиля текущего пользователя.
    Требуется аутентификация.

    PUT/PATCH /api/auth/profile/update/
    Header: Authorization: Bearer <token>
    {
        "first_name": "Иван",
        "last_name": "Иванов",
        "middle_name": "Иванович"
    }
    """
    serializer = UserUpdateSerializer(request.user, data=request.data, partial=True)

    if serializer.is_valid():
        user = serializer.save()
        return Response({
            'message': 'Профиль успешно обновлен',
            'user': UserSerializer(user).data
        }, status=status.HTTP_200_OK)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['DELETE'])
@require_authentication
def delete_account(request):
    """
    Мягкое удаление аккаунта (is_active=False).
    Требуется аутентификация.

    DELETE /api/auth/account/delete/
    Header: Authorization: Bearer <token>
    """
    user = request.user
    user.is_active = False
    user.save()

    # Добавляем токен в черный список
    if hasattr(request, 'auth_token') and request.auth_token:
        blacklist_token(request.auth_token)

    return Response({
        'message': 'Аккаунт успешно удален'
    }, status=status.HTTP_200_OK)


# ===== Админские эндпоинты =====

@api_view(['GET'])
@require_admin
def list_roles(request):
    """
    Получение списка всех ролей.
    Требуются права администратора.

    GET /api/auth/admin/roles/
    """
    roles = Role.objects.all()
    serializer = RoleSerializer(roles, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['POST'])
@require_admin
def create_role(request):
    """
    Создание новой роли.
    Требуются права администратора.

    POST /api/auth/admin/roles/
    {
        "name": "manager",
        "description": "Менеджер системы"
    }
    """
    serializer = RoleSerializer(data=request.data)

    if serializer.is_valid():
        role = serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@require_admin
def list_business_elements(request):
    """
    Получение списка бизнес-элементов.
    Требуются права администратора.

    GET /api/auth/admin/business-elements/
    """
    elements = BusinessElement.objects.all()
    serializer = BusinessElementSerializer(elements, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['POST'])
@require_admin
def create_business_element(request):
    """
    Создание нового бизнес-элемента.
    Требуются права администратора.

    POST /api/auth/admin/business-elements/
    {
        "name": "Товары",
        "code": "products",
        "description": "Управление товарами"
    }
    """
    serializer = BusinessElementSerializer(data=request.data)

    if serializer.is_valid():
        element = serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@require_admin
def list_access_rules(request):
    """
    Получение списка всех правил доступа.
    Требуются права администратора.

    GET /api/auth/admin/access-rules/
    """
    rules = AccessRule.objects.all().select_related('role', 'business_element')
    serializer = AccessRuleSerializer(rules, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['POST'])
@require_admin
def create_access_rule(request):
    """
    Создание нового правила доступа.
    Требуются права администратора.

    POST /api/auth/admin/access-rules/
    {
        "role_id": 1,
        "business_element_id": 2,
        "read_permission": true,
        "read_all_permission": false,
        "create_permission": true,
        "update_permission": true,
        "update_all_permission": false,
        "delete_permission": true,
        "delete_all_permission": false
    }
    """
    serializer = AccessRuleSerializer(data=request.data)

    if serializer.is_valid():
        rule = serializer.save()
        return Response(
            AccessRuleSerializer(rule).data,
            status=status.HTTP_201_CREATED
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PUT', 'PATCH'])
@require_admin
def update_access_rule(request, rule_id):
    """
    Обновление правила доступа.
    Требуются права администратора.

    PUT/PATCH /api/auth/admin/access-rules/<rule_id>/
    {
        "read_all_permission": true,
        "update_all_permission": true
    }
    """
    try:
        rule = AccessRule.objects.get(id=rule_id)
    except AccessRule.DoesNotExist:
        return Response(
            {'error': 'Правило доступа не найдено'},
            status=status.HTTP_404_NOT_FOUND
        )

    serializer = AccessRuleSerializer(rule, data=request.data, partial=True)

    if serializer.is_valid():
        rule = serializer.save()
        return Response(
            AccessRuleSerializer(rule).data,
            status=status.HTTP_200_OK
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['DELETE'])
@require_admin
def delete_access_rule(request, rule_id):
    """
    Удаление правила доступа.
    Требуются права администратора.

    DELETE /api/auth/admin/access-rules/<rule_id>/
    """
    try:
        rule = AccessRule.objects.get(id=rule_id)
    except AccessRule.DoesNotExist:
        return Response(
            {'error': 'Правило доступа не найдено'},
            status=status.HTTP_404_NOT_FOUND
        )

    rule.delete()
    return Response(
        {'message': 'Правило доступа успешно удалено'},
        status=status.HTTP_200_OK
    )


# ===== Mock Views для демонстрации системы прав =====

@api_view(['GET'])
@require_authentication
def mock_products_list(request):
    """
    Mock endpoint для получения списка товаров.
    Демонстрирует работу системы прав доступа.

    GET /api/auth/mock/products/
    """
    from .permissions import has_permission

    # Проверяем права на чтение всех товаров
    if has_permission(request.user, 'products', 'read_all'):
        products = [
            {'id': 1, 'name': 'Ноутбук', 'price': 50000, 'owner_id': 1},
            {'id': 2, 'name': 'Мышь', 'price': 1000, 'owner_id': 2},
            {'id': 3, 'name': 'Клавиатура', 'price': 3000, 'owner_id': 1},
        ]
        return Response({'products': products}, status=status.HTTP_200_OK)

    # Проверяем права на чтение своих товаров
    elif has_permission(request.user, 'products', 'read'):
        products = [
            {'id': 1, 'name': 'Ноутбук', 'price': 50000, 'owner_id': request.user.id},
        ]
        return Response({'products': products}, status=status.HTTP_200_OK)

    return Response(
        {'error': 'Доступ запрещен. Нет прав на просмотр товаров.'},
        status=status.HTTP_403_FORBIDDEN
    )


@api_view(['POST'])
@require_authentication
def mock_products_create(request):
    """
    Mock endpoint для создания товара.
    Демонстрирует работу системы прав доступа.

    POST /api/auth/mock/products/
    {
        "name": "Товар",
        "price": 1000
    }
    """
    from .permissions import has_permission

    if not has_permission(request.user, 'products', 'create'):
        return Response(
            {'error': 'Доступ запрещен. Нет прав на создание товаров.'},
            status=status.HTTP_403_FORBIDDEN
        )

    name = request.data.get('name')
    price = request.data.get('price')

    return Response({
        'message': 'Товар успешно создан',
        'product': {
            'id': 999,
            'name': name,
            'price': price,
            'owner_id': request.user.id
        }
    }, status=status.HTTP_201_CREATED)
