# Guardian Gate - Система аутентификации и авторизации

Собственная реализация системы аутентификации и авторизации для Django без использования готовых решений "из коробки".

## Описание проекта

**Guardian Gate** (Страж Ворот) - это backend-приложение, реализующее полноценную систему управления доступом к ресурсам с гранулярными разрешениями.

### Основные особенности

- Кастомная модель пользователя с хешированием паролей через bcrypt
- JWT-based аутентификация
- Гранулярная система разграничения прав доступа (RBAC)
- Owner-based permissions (свои/все объекты)
- REST API с полным функционалом
- Мягкое удаление пользователей

## Архитектура системы разграничения прав

### Схема базы данных

Система построена на 4 основных таблицах:

#### 1. **Users** (Пользователи)
```
- id: PK
- email: unique
- password_hash: string (bcrypt)
- first_name, last_name, middle_name: string
- role_id: FK → roles.id
- is_active: boolean
- created_at, updated_at: timestamp
```

#### 2. **Roles** (Роли)
```
- id: PK
- name: string (unique) - admin, manager, user, guest
- description: text
- created_at, updated_at: timestamp
```

#### 3. **Business_Elements** (Бизнес-объекты)
```
- id: PK
- name: string
- code: string (unique) - users, products, orders, access_rules
- description: text
- created_at, updated_at: timestamp
```

#### 4. **Access_Rules** (Правила доступа)
```
- id: PK
- role_id: FK → roles.id
- business_element_id: FK → business_elements.id
- read_permission: boolean
- read_all_permission: boolean
- create_permission: boolean
- update_permission: boolean
- update_all_permission: boolean
- delete_permission: boolean
- delete_all_permission: boolean
- created_at, updated_at: timestamp

UNIQUE(role_id, business_element_id)
```

### Логика разрешений

Система поддерживает два уровня доступа:

1. **Обычные разрешения** (`read`, `update`, `delete`)
   - Позволяют работать только со СВОИМИ объектами
   - Проверяется `owner_id == user.id`

2. **Расширенные разрешения** (`read_all`, `update_all`, `delete_all`)
   - Позволяют работать со ВСЕМИ объектами в системе
   - Не требуют проверки ownership

**Пример:**
- `read_permission=True` + `read_all_permission=False` → может читать только свои объекты
- `read_permission=True` + `read_all_permission=True` → может читать все объекты
- `create_permission=True` → может создавать новые объекты (owner автоматически устанавливается)

### Пример матрицы прав

| Роль | Товары | Заказы | Пользователи | Правила доступа |
|------|--------|---------|--------------|-----------------|
| **Admin** | Полный доступ | Полный доступ | Полный доступ | Полный доступ |
| **Manager** | Полный доступ | Чтение всех, редактирование своих | - | - |
| **User** | Только чтение | Создание и управление своими | - | - |
| **Guest** | Только чтение | - | - | - |

## Технологический стек

- **Backend:** Django 5.0.1, Django REST Framework 3.14.0
- **База данных:** PostgreSQL
- **Аутентификация:** JWT (PyJWT 2.8.0)
- **Хеширование паролей:** bcrypt 4.1.2
- **Переменные окружения:** python-dotenv 1.0.1

## Установка и запуск

### 1. Клонирование репозитория
```bash
git clone <repository-url>
cd "Effective Mobile"
```

### 2. Создание виртуального окружения
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows
```

### 3. Установка зависимостей
```bash
pip install -r requirements.txt
```

### 4. Настройка переменных окружения
```bash
cp .env.example .env
# Отредактируйте .env, укажите параметры подключения к PostgreSQL
```

### 5. Создание базы данных
```sql
CREATE DATABASE auth_system_db;
```

### 6. Применение миграций
```bash
python manage.py makemigrations
python manage.py migrate
```

### 7. Заполнение тестовыми данными
```bash
python manage.py seed_data
```

Будут созданы тестовые учетные записи:
- `admin@example.com` / `admin123` (полный доступ)
- `manager@example.com` / `manager123` (управление товарами и заказами)
- `user@example.com` / `user123` (чтение товаров, свои заказы)

### 8. Запуск сервера
```bash
python manage.py runserver
```

API будет доступен по адресу: `http://127.0.0.1:8000/`

## API Endpoints

### Публичные эндпоинты

#### Регистрация
```http
POST /api/auth/register/
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123",
  "password_confirm": "password123",
  "first_name": "Иван",
  "last_name": "Иванов",
  "middle_name": "Иванович"
}
```

#### Вход
```http
POST /api/auth/login/
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123"
}
```

**Ответ:**
```json
{
  "message": "Успешный вход в систему",
  "user": { ... },
  "token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

### Эндпоинты с аутентификацией

Требуют заголовок: `Authorization: Bearer <token>`

#### Профиль пользователя
```http
GET /api/auth/profile/
```

#### Обновление профиля
```http
PUT /api/auth/profile/update/
Content-Type: application/json

{
  "first_name": "Новое Имя",
  "last_name": "Новая Фамилия"
}
```

#### Выход
```http
POST /api/auth/logout/
```

#### Удаление аккаунта (мягкое)
```http
DELETE /api/auth/account/delete/
```

### Админские эндпоинты

Требуют роль `admin`

#### Управление ролями
```http
GET /api/auth/admin/roles/
POST /api/auth/admin/roles/create/
```

#### Управление бизнес-элементами
```http
GET /api/auth/admin/business-elements/
POST /api/auth/admin/business-elements/create/
```

#### Управление правилами доступа
```http
GET /api/auth/admin/access-rules/
POST /api/auth/admin/access-rules/create/
PUT /api/auth/admin/access-rules/<id>/
DELETE /api/auth/admin/access-rules/<id>/delete/
```

**Пример создания правила:**
```json
{
  "role_id": 2,
  "business_element_id": 1,
  "read_permission": true,
  "read_all_permission": false,
  "create_permission": true,
  "update_permission": true,
  "update_all_permission": false,
  "delete_permission": false,
  "delete_all_permission": false
}
```

### Mock эндпоинты (демонстрация системы прав)

#### Список товаров
```http
GET /api/auth/mock/products/
```
- Если есть `read_all_permission` → возвращает все товары
- Если есть только `read_permission` → возвращает только свои товары
- Иначе → 403 Forbidden

#### Создание товара
```http
POST /api/auth/mock/products/create/
Content-Type: application/json

{
  "name": "Новый товар",
  "price": 5000
}
```
- Проверяет наличие `create_permission`
- Автоматически устанавливает `owner_id`

## Детали реализации

### Аутентификация (Authentication)

**JWT Tokens**
- Создаются при login/register
- Срок действия: 60 минут (настраивается в `.env`)
- Хранят `user_id` и временные метки
- Проверяются middleware перед каждым запросом

**Token Blacklist**
- In-memory хранилище для недействительных токенов
- Токены добавляются при logout или удалении аккаунта
- В продакшене рекомендуется использовать Redis

**Middleware (`JWTAuthenticationMiddleware`)**
- Извлекает токен из заголовка `Authorization: Bearer <token>`
- Валидирует токен и загружает пользователя
- Устанавливает `request.user` перед обработкой запроса

### Авторизация (Authorization)

**Декораторы проверки прав:**

1. `@require_authentication`
   - Проверяет наличие `request.user`
   - Возвращает 401 если не залогинен

2. `@require_permission(business_element_code, action)`
   - Проверяет права на конкретное действие
   - Возвращает 403 если нет прав

3. `@require_admin`
   - Проверяет роль администратора
   - Shortcut для админских эндпоинтов

**Функция `has_permission(user, business_element_code, action, owner_id=None)`**
- Загружает правило доступа из БД
- Проверяет соответствующий флаг разрешения
- Для owner-based действий проверяет `owner_id == user.id`

### Безопасность

- Пароли хешируются с помощью bcrypt (salt rounds: 12)
- JWT токены подписываются секретным ключом
- CSRF защита отключена для API (stateless)
- Мягкое удаление пользователей (is_active=False)
- Валидация всех входных данных через serializers

## HTTP статус-коды

- `200 OK` - Успешный запрос
- `201 Created` - Объект создан
- `400 Bad Request` - Ошибка валидации
- `401 Unauthorized` - Требуется аутентификация
- `403 Forbidden` - Нет прав доступа
- `404 Not Found` - Объект не найден

## Структура проекта

```
.
├── authentication/          # Основное приложение
│   ├── management/
│   │   └── commands/
│   │       └── seed_data.py     # Команда для заполнения БД
│   ├── admin.py                 # Админ-панель Django
│   ├── apps.py
│   ├── jwt_utils.py             # JWT утилиты
│   ├── middleware.py            # Кастомный middleware
│   ├── models.py                # Модели БД
│   ├── permissions.py           # Система проверки прав
│   ├── serializers.py           # DRF serializers
│   ├── urls.py                  # URL маршруты
│   └── views.py                 # API views
├── guardian_gate/           # Настройки проекта
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Возможные улучшения

1. **Redis для Token Blacklist** - более производительное решение
2. **Refresh Tokens** - обновление access token без повторного логина
3. **Rate Limiting** - защита от брутфорса
4. **Logging** - детальное логирование действий
5. **Pagination** - для списковых эндпоинтов
6. **Filtering & Searching** - расширенные возможности поиска
7. **Unit Tests** - покрытие тестами
8. **Docker** - контейнеризация приложения
9. **API Documentation** - Swagger/OpenAPI
10. **Webhooks** - уведомления об изменениях прав

## Автор

Тестовое задание для **Effective Mobile**

## Лицензия

MIT License
