"""
URL конфигурация для authentication приложения.
"""
from django.urls import path
from . import views

urlpatterns = [
    # Публичные эндпоинты
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),

    # Требуют аутентификации
    path('logout/', views.logout, name='logout'),
    path('profile/', views.profile, name='profile'),
    path('profile/update/', views.update_profile, name='update_profile'),
    path('account/delete/', views.delete_account, name='delete_account'),

    # Админские эндпоинты - управление ролями
    path('admin/roles/', views.list_roles, name='list_roles'),
    path('admin/roles/create/', views.create_role, name='create_role'),

    # Админские эндпоинты - управление бизнес-элементами
    path('admin/business-elements/', views.list_business_elements, name='list_business_elements'),
    path('admin/business-elements/create/', views.create_business_element, name='create_business_element'),

    # Админские эндпоинты - управление правилами доступа
    path('admin/access-rules/', views.list_access_rules, name='list_access_rules'),
    path('admin/access-rules/create/', views.create_access_rule, name='create_access_rule'),
    path('admin/access-rules/<int:rule_id>/', views.update_access_rule, name='update_access_rule'),
    path('admin/access-rules/<int:rule_id>/delete/', views.delete_access_rule, name='delete_access_rule'),

    # Mock эндпоинты для демонстрации
    path('mock/products/', views.mock_products_list, name='mock_products_list'),
    path('mock/products/create/', views.mock_products_create, name='mock_products_create'),
]
