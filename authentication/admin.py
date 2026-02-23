"""
Регистрация моделей в админ-панели Django.
"""
from django.contrib import admin
from .models import User, Role, BusinessElement, AccessRule


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'created_at')
    search_fields = ('name',)
    ordering = ('name',)


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('email', 'get_full_name', 'role', 'is_active', 'created_at')
    list_filter = ('is_active', 'role', 'created_at')
    search_fields = ('email', 'first_name', 'last_name')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at', 'password_hash')

    fieldsets = (
        ('Основная информация', {
            'fields': ('email', 'first_name', 'last_name', 'middle_name')
        }),
        ('Роль и права', {
            'fields': ('role', 'is_active')
        }),
        ('Системная информация', {
            'fields': ('password_hash', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(BusinessElement)
class BusinessElementAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'created_at')
    search_fields = ('name', 'code')
    ordering = ('name',)


@admin.register(AccessRule)
class AccessRuleAdmin(admin.ModelAdmin):
    list_display = (
        'role',
        'business_element',
        'read_all_permission',
        'create_permission',
        'update_all_permission',
        'delete_all_permission'
    )
    list_filter = ('role', 'business_element')
    ordering = ('role', 'business_element')

    fieldsets = (
        ('Основная информация', {
            'fields': ('role', 'business_element')
        }),
        ('Разрешения на чтение', {
            'fields': ('read_permission', 'read_all_permission')
        }),
        ('Разрешения на создание', {
            'fields': ('create_permission',)
        }),
        ('Разрешения на обновление', {
            'fields': ('update_permission', 'update_all_permission')
        }),
        ('Разрешения на удаление', {
            'fields': ('delete_permission', 'delete_all_permission')
        }),
    )
