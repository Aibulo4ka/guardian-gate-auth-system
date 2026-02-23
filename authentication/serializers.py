"""
Serializers для API.
"""
from rest_framework import serializers
from .models import User, Role, BusinessElement, AccessRule


class RoleSerializer(serializers.ModelSerializer):
    """Сериализатор для ролей."""

    class Meta:
        model = Role
        fields = ['id', 'name', 'description', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class UserRegistrationSerializer(serializers.Serializer):
    """Сериализатор для регистрации пользователя."""

    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, min_length=6)
    password_confirm = serializers.CharField(write_only=True, required=True)
    first_name = serializers.CharField(required=True, max_length=100)
    last_name = serializers.CharField(required=True, max_length=100)
    middle_name = serializers.CharField(required=False, allow_blank=True, max_length=100)

    def validate(self, data):
        """Валидация данных регистрации."""
        # Проверяем совпадение паролей
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError("Пароли не совпадают")

        # Проверяем уникальность email
        if User.objects.filter(email=data['email']).exists():
            raise serializers.ValidationError("Пользователь с таким email уже существует")

        return data

    def create(self, validated_data):
        """Создание нового пользователя."""
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')

        # Создаем пользователя с ролью 'user' по умолчанию
        user = User(**validated_data)
        user.set_password(password)

        # Назначаем базовую роль
        try:
            user_role = Role.objects.get(name='user')
            user.role = user_role
        except Role.DoesNotExist:
            pass

        user.save()
        return user


class UserLoginSerializer(serializers.Serializer):
    """Сериализатор для входа пользователя."""

    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True)


class UserSerializer(serializers.ModelSerializer):
    """Сериализатор для отображения пользователя."""

    role = RoleSerializer(read_only=True)
    full_name = serializers.CharField(source='get_full_name', read_only=True)

    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'first_name',
            'last_name',
            'middle_name',
            'full_name',
            'role',
            'is_active',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class UserUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для обновления профиля пользователя."""

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'middle_name']

    def update(self, instance, validated_data):
        """Обновление данных пользователя."""
        instance.first_name = validated_data.get('first_name', instance.first_name)
        instance.last_name = validated_data.get('last_name', instance.last_name)
        instance.middle_name = validated_data.get('middle_name', instance.middle_name)
        instance.save()
        return instance


class BusinessElementSerializer(serializers.ModelSerializer):
    """Сериализатор для бизнес-элементов."""

    class Meta:
        model = BusinessElement
        fields = ['id', 'name', 'code', 'description', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class AccessRuleSerializer(serializers.ModelSerializer):
    """Сериализатор для правил доступа."""

    role = RoleSerializer(read_only=True)
    business_element = BusinessElementSerializer(read_only=True)
    role_id = serializers.IntegerField(write_only=True)
    business_element_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = AccessRule
        fields = [
            'id',
            'role',
            'role_id',
            'business_element',
            'business_element_id',
            'read_permission',
            'read_all_permission',
            'create_permission',
            'update_permission',
            'update_all_permission',
            'delete_permission',
            'delete_all_permission',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
