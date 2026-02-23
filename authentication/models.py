"""
Модели для системы аутентификации и авторизации.
Реализация собственной системы разграничения прав доступа.
"""
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
import bcrypt


class UserManager(BaseUserManager):
    """Менеджер для кастомной модели User."""

    def create_user(self, email, password=None, **extra_fields):
        """Создание обычного пользователя."""
        if not email:
            raise ValueError('Email обязателен для создания пользователя')

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)

        if password:
            # Хешируем пароль с помощью bcrypt
            user.password_hash = bcrypt.hashpw(
                password.encode('utf-8'),
                bcrypt.gensalt()
            ).decode('utf-8')

        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """Создание суперпользователя (админа)."""
        extra_fields.setdefault('first_name', 'Admin')
        extra_fields.setdefault('last_name', 'User')

        user = self.create_user(email, password, **extra_fields)

        # Назначаем роль администратора
        admin_role, _ = Role.objects.get_or_create(
            name='admin',
            defaults={'description': 'Полный доступ к системе'}
        )
        user.role = admin_role
        user.save(using=self._db)

        return user


class Role(models.Model):
    """
    Роли пользователей в системе.
    Примеры: admin, manager, user, guest
    """
    name = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='Название роли'
    )
    description = models.TextField(
        blank=True,
        verbose_name='Описание роли'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'roles'
        verbose_name = 'Роль'
        verbose_name_plural = 'Роли'

    def __str__(self):
        return self.name


class User(AbstractBaseUser):
    """
    Кастомная модель пользователя.
    Не используем готовую модель Django, создаем свою с нуля.
    """
    email = models.EmailField(
        unique=True,
        verbose_name='Email'
    )
    password_hash = models.CharField(
        max_length=255,
        verbose_name='Хеш пароля'
    )

    # ФИО пользователя
    first_name = models.CharField(
        max_length=100,
        verbose_name='Имя'
    )
    last_name = models.CharField(
        max_length=100,
        verbose_name='Фамилия'
    )
    middle_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Отчество'
    )

    # Роль пользователя в системе
    role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        related_name='users',
        verbose_name='Роль'
    )

    # Мягкое удаление - пользователь остается в БД, но не может логиниться
    is_active = models.BooleanField(
        default=True,
        verbose_name='Активен'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    class Meta:
        db_table = 'users'
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return f"{self.get_full_name()} ({self.email})"

    def get_full_name(self):
        """Возвращает полное имя пользователя."""
        parts = [self.last_name, self.first_name]
        if self.middle_name:
            parts.append(self.middle_name)
        return ' '.join(parts)

    def check_password(self, raw_password):
        """Проверка пароля через bcrypt."""
        return bcrypt.checkpw(
            raw_password.encode('utf-8'),
            self.password_hash.encode('utf-8')
        )

    def set_password(self, raw_password):
        """Установка нового пароля."""
        self.password_hash = bcrypt.hashpw(
            raw_password.encode('utf-8'),
            bcrypt.gensalt()
        ).decode('utf-8')


class BusinessElement(models.Model):
    """
    Объекты бизнес-логики, к которым применяется система доступа.
    Примеры: users, products, orders, stores, access_rules
    """
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Название элемента'
    )
    code = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='Код элемента',
        help_text='Технический идентификатор для использования в коде'
    )
    description = models.TextField(
        blank=True,
        verbose_name='Описание'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'business_elements'
        verbose_name = 'Бизнес-объект'
        verbose_name_plural = 'Бизнес-объекты'

    def __str__(self):
        return self.name


class AccessRule(models.Model):
    """
    Правила доступа для каждой роли к каждому бизнес-элементу.
    Определяет, какие действия может совершать роль с конкретным объектом.

    Логика разрешений:
    - read_permission: может читать свои объекты (owner)
    - read_all_permission: может читать все объекты
    - create_permission: может создавать новые объекты
    - update_permission: может редактировать свои объекты
    - update_all_permission: может редактировать все объекты
    - delete_permission: может удалять свои объекты
    - delete_all_permission: может удалять все объекты
    """
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name='access_rules',
        verbose_name='Роль'
    )
    business_element = models.ForeignKey(
        BusinessElement,
        on_delete=models.CASCADE,
        related_name='access_rules',
        verbose_name='Бизнес-элемент'
    )

    # Разрешения на чтение
    read_permission = models.BooleanField(
        default=False,
        verbose_name='Чтение своих'
    )
    read_all_permission = models.BooleanField(
        default=False,
        verbose_name='Чтение всех'
    )

    # Разрешения на создание
    create_permission = models.BooleanField(
        default=False,
        verbose_name='Создание'
    )

    # Разрешения на обновление
    update_permission = models.BooleanField(
        default=False,
        verbose_name='Обновление своих'
    )
    update_all_permission = models.BooleanField(
        default=False,
        verbose_name='Обновление всех'
    )

    # Разрешения на удаление
    delete_permission = models.BooleanField(
        default=False,
        verbose_name='Удаление своих'
    )
    delete_all_permission = models.BooleanField(
        default=False,
        verbose_name='Удаление всех'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'access_rules'
        verbose_name = 'Правило доступа'
        verbose_name_plural = 'Правила доступа'
        unique_together = ['role', 'business_element']  # одно правило на роль+элемент

    def __str__(self):
        return f"{self.role.name} -> {self.business_element.name}"
