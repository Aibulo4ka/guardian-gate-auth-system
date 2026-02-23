# Техническая документация системы аутентификации и авторизации

## 🔥 Решение критической проблемы с Django REST Framework

### Проблема
При разработке возникла сложная проблема: токен успешно извлекался из заголовка, пользователь находился в базе, middleware устанавливал `request.user`, но в декораторе view функции `request.user` оказывался `None`, что приводило к ошибке 401 Unauthorized.

### Диагностика
```
DEBUG: User set successfully: user@example.com  # middleware успешно установил пользователя
DEBUG DECORATOR: request.user: None              # но в декораторе он уже None!
```

### Причина
Django REST Framework имеет свою собственную систему аутентификации, которая выполняется **во время обработки view**, а не в middleware. Когда DRF видит `@api_view` декоратор, он запускает свой процесс аутентификации, который:
1. Вызывает классы из `DEFAULT_AUTHENTICATION_CLASSES`
2. Если классов нет или они не вернули пользователя, устанавливает `request.user = None` (из-за настройки `UNAUTHENTICATED_USER: None`)
3. Это происходит **после** middleware, но **до** наших декораторов

### Решение
Создали кастомный DRF authentication класс `JWTAuthentication`, который интегрируется с системой DRF:

```python
# authentication/authentication.py
class JWTAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return None

        token = auth_header.split(' ')[1]
        user = get_user_from_token(token)

        if not user:
            return None

        return (user, token)  # DRF установит request.user автоматически
```

Этот класс вызывается DRF автоматически для каждого `@api_view`, и DRF сам устанавливает `request.user` на основе возвращенного значения.

### Итог
- ❌ Middleware для JWT аутентификации - работает, но DRF его перезаписывает
- ✅ DRF Authentication класс - правильный способ интеграции с Django REST Framework

---

## 🏗️ Архитектура системы

### Компоненты системы

```
┌─────────────────────────────────────────────────────────┐
│                    HTTP Request                          │
│              Authorization: Bearer <token>               │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│              Django Middleware Stack                     │
│  - CORS Middleware (добавляет CORS заголовки)           │
│  - AuthenticationMiddleware (для admin панели)          │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│           DRF Authentication System                      │
│  - Вызывает JWTAuthentication.authenticate()            │
│  - Извлекает токен из заголовка                         │
│  - Валидирует JWT и извлекает user_id                   │
│  - Находит пользователя в БД                            │
│  - Устанавливает request.user                           │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│            Custom Permission Decorators                  │
│  - @require_authentication (проверяет request.user)     │
│  - @require_admin (проверяет роль admin)                │
│  - @require_permission (проверяет AccessRule)           │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│                  View Function                           │
│              Бизнес-логика эндпоинта                     │
└─────────────────────────────────────────────────────────┘
```

---

## 🔐 Система аутентификации (Authentication)

### JWT токены

**Создание токена** (`jwt_utils.py`):
```python
def create_access_token(user_id):
    payload = {
        'user_id': user_id,
        'exp': datetime.utcnow() + timedelta(minutes=60),  # срок жизни
        'iat': datetime.utcnow(),  # время создания
    }
    token = jwt.encode(payload, JWT_SECRET_KEY, algorithm='HS256')
    return token
```

**Валидация токена**:
```python
def validate_token(token):
    # Проверяем, не в черном списке ли токен
    if is_token_blacklisted(token):
        return None

    # Декодируем и валидируем
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        return None  # Токен истек
    except jwt.InvalidTokenError:
        return None  # Токен невалиден
```

**Черный список токенов**:
При logout токен добавляется в черный список (в памяти):
```python
TOKEN_BLACKLIST = set()

def blacklist_token(token):
    TOKEN_BLACKLIST.add(token)
```

**Примечание**: В production черный список должен храниться в Redis или БД.

---

## 🛡️ Система авторизации (Authorization)

### Модель данных

```
User (Пользователь)
├── email (уникальный)
├── password_hash (bcrypt)
├── role_id → Role
└── is_active (для soft delete)

Role (Роль)
├── name (admin, manager, user)
└── description

BusinessElement (Бизнес-элемент)
├── code (products, orders, users)
└── description

AccessRule (Правило доступа)
├── role_id → Role
├── business_element_id → BusinessElement
├── read_permission (свои записи)
├── read_all_permission (все записи)
├── create_permission
├── update_permission (свои записи)
├── update_all_permission (все записи)
├── delete_permission (свои записи)
└── delete_all_permission (все записи)
```

### Гранулярная система прав

**Концепция "свои" vs "все"**:
- `read_permission` - может читать только свои записи
- `read_all_permission` - может читать все записи

**Проверка прав** (`permissions.py`):
```python
def has_permission(user, business_element_code, action, owner_id=None):
    # Находим правило доступа для роли пользователя
    access_rule = AccessRule.objects.get(
        role=user.role,
        business_element__code=business_element_code
    )

    # Для действий read/update/delete проверяем владельца
    if action in ['read', 'update', 'delete'] and owner_id:
        # Если есть _all разрешение - даем доступ
        if getattr(access_rule, f"{action}_all_permission"):
            return True

        # Иначе проверяем владельца
        if getattr(access_rule, f"{action}_permission") and owner_id == user.id:
            return True
        return False

    # Для create и _all действий просто проверяем флаг
    return getattr(access_rule, f"{action}_permission")
```

### Пример работы

**Пользователь с ролью "user"**:
- `products.read_permission = True` - видит только свои товары
- `products.read_all_permission = False` - не видит чужие товары

**Пользователь с ролью "manager"**:
- `products.read_all_permission = True` - видит все товары

**Код в view**:
```python
@api_view(['GET'])
@require_authentication
def mock_products_list(request):
    if has_permission(request.user, 'products', 'read_all'):
        products = get_all_products()  # все товары
    elif has_permission(request.user, 'products', 'read'):
        products = get_user_products(request.user.id)  # только свои
    else:
        return Response({'error': 'Доступ запрещен'}, status=403)

    return Response({'products': products})
```

---

## 🔑 Безопасность

### Хеширование паролей

Используется **bcrypt** (не Django's PBKDF2):
```python
import bcrypt

def set_password(self, raw_password):
    salt = bcrypt.gensalt()
    self.password_hash = bcrypt.hashpw(
        raw_password.encode('utf-8'),
        salt
    ).decode('utf-8')

def check_password(self, raw_password):
    return bcrypt.checkpw(
        raw_password.encode('utf-8'),
        self.password_hash.encode('utf-8')
    )
```

### JWT секреты

Хранятся в `.env` файле:
```
JWT_SECRET_KEY=your-super-secret-key-here
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
```

**Важно**: В production используйте криптографически стойкий ключ длиной минимум 256 бит.

### CORS для разработки

Для тестирования через HTML файл добавлен простой CORS middleware:
```python
class CorsMiddleware:
    def _add_cors_headers(self, response):
        response['Access-Control-Allow-Origin'] = '*'
        response['Access-Control-Allow-Methods'] = 'GET, POST, PUT, PATCH, DELETE, OPTIONS'
        response['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
```

**Важно**: В production используйте `django-cors-headers` с белым списком доменов.

---

## 📡 API Endpoints

### Публичные эндпоинты

**POST /api/auth/register/** - Регистрация
```json
{
  "email": "user@example.com",
  "password": "password123",
  "password_confirm": "password123",
  "first_name": "Иван",
  "last_name": "Иванов",
  "middle_name": "Иванович"
}
```

**POST /api/auth/login/** - Вход
```json
{
  "email": "user@example.com",
  "password": "password123"
}
```

Ответ:
```json
{
  "message": "Успешный вход в систему",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "first_name": "Иван",
    "last_name": "Иванов",
    "role": {
      "id": 3,
      "name": "user"
    }
  },
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

### Эндпоинты с аутентификацией

**GET /api/auth/profile/** - Получить профиль
```
Header: Authorization: Bearer <token>
```

**PUT /api/auth/profile/update/** - Обновить профиль

**POST /api/auth/logout/** - Выход (добавляет токен в blacklist)

**DELETE /api/auth/account/delete/** - Мягкое удаление аккаунта

### Админские эндпоинты

Требуют роль `admin`:

**GET /api/auth/admin/roles/** - Список ролей

**POST /api/auth/admin/roles/** - Создать роль

**GET /api/auth/admin/business-elements/** - Список бизнес-элементов

**POST /api/auth/admin/business-elements/** - Создать бизнес-элемент

**GET /api/auth/admin/access-rules/** - Список правил доступа

**POST /api/auth/admin/access-rules/** - Создать правило

**PUT /api/auth/admin/access-rules/<id>/** - Обновить правило

**DELETE /api/auth/admin/access-rules/<id>/** - Удалить правило

---

## 🎯 Управление ролями и пользователями

### 1. Через management команду (текущий способ)
```bash
python manage.py seed_data
```

### 2. Через админские API эндпоинты

**Создание роли** (требуется токен админа):
```bash
curl -X POST http://127.0.0.1:8000/api/auth/admin/roles/ \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "moderator",
    "description": "Модератор контента"
  }'
```

**Создание правила доступа**:
```bash
curl -X POST http://127.0.0.1:8000/api/auth/admin/access-rules/ \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "role_id": 4,
    "business_element_id": 1,
    "read_permission": true,
    "read_all_permission": true,
    "create_permission": false,
    "update_permission": true,
    "update_all_permission": false,
    "delete_permission": false,
    "delete_all_permission": false
  }'
```

**Обновление правила доступа**:
```bash
curl -X PATCH http://127.0.0.1:8000/api/auth/admin/access-rules/5/ \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '{
    "read_all_permission": true
  }'
```

### 3. Через Django Admin панель

Django admin доступен по адресу `/admin/`, но требует создания суперпользователя:
```bash
python manage.py createsuperuser
```

Затем можно управлять всеми моделями через веб-интерфейс.

### 4. Через Python shell

```bash
python manage.py shell
```

```python
from authentication.models import User, Role, BusinessElement, AccessRule

# Создание роли
role = Role.objects.create(
    name='moderator',
    description='Модератор контента'
)

# Создание пользователя
user = User.objects.create(
    email='moderator@example.com',
    first_name='Модератор',
    last_name='Модераторов',
    role=role
)
user.set_password('moderator123')
user.save()

# Создание правила доступа
rule = AccessRule.objects.create(
    role=role,
    business_element=BusinessElement.objects.get(code='products'),
    read_permission=True,
    read_all_permission=True,
    create_permission=True,
    update_permission=True,
    update_all_permission=False,
    delete_permission=True,
    delete_all_permission=False
)
```

---

## 🧪 Тестирование

### test_api.html

**Зачем нужен?**
- Интерактивное тестирование всех эндпоинтов
- Визуальная демонстрация работы системы прав
- Удобный способ показать функционал на собеседовании

**Включать в Git?**
✅ **ДА**, потому что:
- Это часть демонстрации функционала
- Показывает полноту реализации
- Удобен для быстрого тестирования после клонирования
- Не содержит чувствительных данных
- Помогает проверяющему легко протестировать систему

**Примечание**: Файл уже включен в репозиторий и упоминается в README.

### Ручное тестирование через curl

**Вход**:
```bash
curl -X POST http://127.0.0.1:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@example.com", "password": "admin123"}'
```

**Получение профиля**:
```bash
curl -X GET http://127.0.0.1:8000/api/auth/profile/ \
  -H "Authorization: Bearer <token>"
```

---

## 📋 Соответствие требованиям

### Проверка по ТЗ

✅ **Создать веб-приложение на Django** - Django 5.0.1

✅ **Реализовать собственную систему аутентификации** - JWT токены без DRF TokenAuthentication

✅ **Реализовать собственную систему авторизации (RBAC)** - Role → AccessRule → BusinessElement

✅ **Использовать PostgreSQL** - настроено и работает

✅ **Использовать bcrypt для паролей** - реализовано в User.set_password()

✅ **JWT токены** - создание, валидация, blacklist

✅ **Гранулярные права** - read/read_all, update/update_all, delete/delete_all

✅ **Owner-based доступ** - проверка owner_id в has_permission()

✅ **REST API** - все CRUD операции для управления правами

✅ **Документация** - README.md + TECHNICAL_NOTES.md

✅ **Не использовать встроенные permissions DRF** - собственная система через декораторы

✅ **Не использовать сторонние пакеты для RBAC** - полностью своя реализация

### Что НЕ нарушено

❌ Не использовали готовые решения для RBAC (django-guardian, django-rules и т.д.)
❌ Не использовали встроенные DRF permissions (IsAuthenticated, IsAdmin и т.д.)
❌ Не использовали DRF TokenAuthentication (свой JWT)
❌ Не использовали Django's встроенную систему permissions (Permission, Group)

### Дополнительные плюсы

✅ Clean code с комментариями на русском
✅ Структурированные git commits
✅ Тестовые данные для быстрого старта
✅ Интерактивный HTML интерфейс для тестирования
✅ Подробная техническая документация

---

## ❓ Возможные вопросы на защите

### 1. Почему используется DRF authentication класс вместо middleware?

**Ответ**: Django REST Framework имеет свою систему аутентификации, которая выполняется во время обработки view. Если использовать только middleware, DRF перезапишет `request.user`. DRF authentication класс интегрируется с системой DRF и вызывается автоматически для каждого `@api_view`.

### 2. Как работает система "свои" vs "все" записи?

**Ответ**: В AccessRule есть пары полей:
- `read_permission` + `read_all_permission`
- `update_permission` + `update_all_permission`
- `delete_permission` + `delete_all_permission`

При проверке прав передается `owner_id`. Если у пользователя есть `_all` разрешение - доступ ко всем записям. Если только базовое разрешение - проверяется `owner_id == user.id`.

### 3. Почему токены хранятся в blacklist в памяти?

**Ответ**: Для простоты демонстрации. В production blacklist должен храниться в Redis (быстро, поддержка TTL) или в БД. Текущая реализация теряет blacklist при перезапуске сервера.

### 4. Как добавить новую роль или изменить права?

**Ответ**: Три способа:
1. Через админские API эндпоинты (POST /api/auth/admin/roles/, POST /api/auth/admin/access-rules/)
2. Через Django admin панель (/admin/)
3. Через Django shell (python manage.py shell)

### 5. Что происходит при logout?

**Ответ**: Токен добавляется в черный список (`TOKEN_BLACKLIST.add(token)`). При следующей попытке использовать этот токен, `validate_token()` проверит blacklist и вернет `None`, что приведет к 401 ошибке.

### 6. Как обрабатывается CORS?

**Ответ**: Создан простой `CorsMiddleware`, который добавляет необходимые заголовки:
- `Access-Control-Allow-Origin: *`
- `Access-Control-Allow-Methods: GET, POST, PUT, PATCH, DELETE, OPTIONS`
- `Access-Control-Allow-Headers: Content-Type, Authorization`

Это позволяет test_api.html делать запросы к API из браузера.

### 7. Почему отключен CSRF middleware?

**Ответ**: CSRF защита нужна для session-based аутентификации. Мы используем stateless JWT токены, где каждый запрос содержит токен в заголовке. CSRF атаки неэффективны против JWT, так как атакующий не может получить токен из localStorage жертвы через CSRF.

### 8. Что такое soft delete?

**Ответ**: Вместо физического удаления записи из БД, мы устанавливаем флаг `is_active = False`. Это позволяет:
- Восстановить аккаунт при необходимости
- Сохранить историю для аудита
- Избежать каскадного удаления связанных данных

### 9. Можно ли расширить систему?

**Ответ**: Да, легко:
- Добавить новые бизнес-элементы (orders, payments, reviews)
- Добавить новые типы прав (approve, reject, export)
- Добавить иерархию ролей (role.parent_role)
- Добавить группы пользователей
- Добавить права на уровне полей (field-level permissions)

### 10. Почему bcrypt, а не Django's PBKDF2?

**Ответ**: По требованию ТЗ. bcrypt:
- Автоматическое солирование
- Защита от GPU-ускоренного брутфорса (медленный по дизайну)
- Проверенный временем алгоритм (1999 год)
- Настраиваемая сложность через cost factor

---

## 🚀 Запуск проекта

1. Клонировать репозиторий
2. Создать виртуальное окружение: `python -m venv venv`
3. Активировать: `venv\Scripts\activate` (Windows) или `source venv/bin/activate` (Linux/Mac)
4. Установить зависимости: `pip install -r requirements.txt`
5. Скопировать `.env.example` в `.env` и настроить БД
6. Выполнить миграции: `python manage.py migrate`
7. Загрузить тестовые данные: `python manage.py seed_data`
8. Запустить сервер: `python manage.py runserver`
9. Открыть `test_api.html` в браузере

---

## 📚 Полезные ссылки

- [JWT RFC 7519](https://tools.ietf.org/html/rfc7519)
- [bcrypt documentation](https://github.com/pyca/bcrypt/)
- [Django REST Framework Authentication](https://www.django-rest-framework.org/api-guide/authentication/)
- [RBAC Model](https://en.wikipedia.org/wiki/Role-based_access_control)

---

**Создано**: 2026-02-23
**Автор**: Python Developer
**Проект**: Guardian Gate - Система аутентификации и авторизации
