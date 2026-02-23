"""
Management команда для заполнения БД тестовыми данными.
Запуск: python manage.py seed_data
"""
from django.core.management.base import BaseCommand
from authentication.models import Role, User, BusinessElement, AccessRule


class Command(BaseCommand):
    help = 'Заполняет БД тестовыми данными для демонстрации системы'

    def handle(self, *args, **options):
        self.stdout.write('Начинаю заполнение БД тестовыми данными...\n')

        # Создаем роли
        self.stdout.write('Создание ролей...')
        admin_role, created = Role.objects.get_or_create(
            name='admin',
            defaults={'description': 'Администратор системы. Полный доступ ко всем ресурсам.'}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Создана роль: {admin_role.name}'))

        manager_role, created = Role.objects.get_or_create(
            name='manager',
            defaults={'description': 'Менеджер. Может управлять товарами и заказами.'}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Создана роль: {manager_role.name}'))

        user_role, created = Role.objects.get_or_create(
            name='user',
            defaults={'description': 'Обычный пользователь. Ограниченный доступ.'}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Создана роль: {user_role.name}'))

        guest_role, created = Role.objects.get_or_create(
            name='guest',
            defaults={'description': 'Гость. Только чтение публичных данных.'}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Создана роль: {guest_role.name}'))

        # Создаем пользователей
        self.stdout.write('\nСоздание пользователей...')

        admin_user, created = User.objects.get_or_create(
            email='admin@example.com',
            defaults={
                'first_name': 'Иван',
                'last_name': 'Админов',
                'middle_name': 'Петрович',
                'role': admin_role
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            self.stdout.write(self.style.SUCCESS(
                f'✓ Создан админ: {admin_user.email} (пароль: admin123)'
            ))

        manager_user, created = User.objects.get_or_create(
            email='manager@example.com',
            defaults={
                'first_name': 'Петр',
                'last_name': 'Менеджеров',
                'middle_name': 'Сидорович',
                'role': manager_role
            }
        )
        if created:
            manager_user.set_password('manager123')
            manager_user.save()
            self.stdout.write(self.style.SUCCESS(
                f'✓ Создан менеджер: {manager_user.email} (пароль: manager123)'
            ))

        regular_user, created = User.objects.get_or_create(
            email='user@example.com',
            defaults={
                'first_name': 'Алексей',
                'last_name': 'Пользователев',
                'middle_name': 'Александрович',
                'role': user_role
            }
        )
        if created:
            regular_user.set_password('user123')
            regular_user.save()
            self.stdout.write(self.style.SUCCESS(
                f'✓ Создан пользователь: {regular_user.email} (пароль: user123)'
            ))

        # Создаем бизнес-элементы
        self.stdout.write('\nСоздание бизнес-элементов...')

        users_element, created = BusinessElement.objects.get_or_create(
            code='users',
            defaults={
                'name': 'Пользователи',
                'description': 'Управление пользователями системы'
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Создан элемент: {users_element.name}'))

        products_element, created = BusinessElement.objects.get_or_create(
            code='products',
            defaults={
                'name': 'Товары',
                'description': 'Управление каталогом товаров'
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Создан элемент: {products_element.name}'))

        orders_element, created = BusinessElement.objects.get_or_create(
            code='orders',
            defaults={
                'name': 'Заказы',
                'description': 'Управление заказами клиентов'
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Создан элемент: {orders_element.name}'))

        access_rules_element, created = BusinessElement.objects.get_or_create(
            code='access_rules',
            defaults={
                'name': 'Правила доступа',
                'description': 'Управление правилами доступа'
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Создан элемент: {access_rules_element.name}'))

        # Создаем правила доступа для админа (полный доступ ко всему)
        self.stdout.write('\nНастройка прав доступа для админа...')
        for element in [users_element, products_element, orders_element, access_rules_element]:
            rule, created = AccessRule.objects.get_or_create(
                role=admin_role,
                business_element=element,
                defaults={
                    'read_permission': True,
                    'read_all_permission': True,
                    'create_permission': True,
                    'update_permission': True,
                    'update_all_permission': True,
                    'delete_permission': True,
                    'delete_all_permission': True,
                }
            )
            if created:
                self.stdout.write(self.style.SUCCESS(
                    f'✓ Admin → {element.name}: полный доступ'
                ))

        # Создаем правила доступа для менеджера
        self.stdout.write('\nНастройка прав доступа для менеджера...')

        # Менеджер: полный доступ к товарам
        rule, created = AccessRule.objects.get_or_create(
            role=manager_role,
            business_element=products_element,
            defaults={
                'read_permission': True,
                'read_all_permission': True,
                'create_permission': True,
                'update_permission': True,
                'update_all_permission': True,
                'delete_permission': True,
                'delete_all_permission': True,
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(
                f'✓ Manager → {products_element.name}: полный доступ'
            ))

        # Менеджер: чтение всех заказов, редактирование/удаление своих
        rule, created = AccessRule.objects.get_or_create(
            role=manager_role,
            business_element=orders_element,
            defaults={
                'read_permission': True,
                'read_all_permission': True,
                'create_permission': True,
                'update_permission': True,
                'update_all_permission': False,
                'delete_permission': True,
                'delete_all_permission': False,
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(
                f'✓ Manager → {orders_element.name}: чтение всех, редактирование своих'
            ))

        # Создаем правила доступа для обычного пользователя
        self.stdout.write('\nНастройка прав доступа для пользователя...')

        # Пользователь: только чтение товаров
        rule, created = AccessRule.objects.get_or_create(
            role=user_role,
            business_element=products_element,
            defaults={
                'read_permission': False,
                'read_all_permission': True,
                'create_permission': False,
                'update_permission': False,
                'update_all_permission': False,
                'delete_permission': False,
                'delete_all_permission': False,
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(
                f'✓ User → {products_element.name}: только чтение'
            ))

        # Пользователь: создание и управление своими заказами
        rule, created = AccessRule.objects.get_or_create(
            role=user_role,
            business_element=orders_element,
            defaults={
                'read_permission': True,
                'read_all_permission': False,
                'create_permission': True,
                'update_permission': True,
                'update_all_permission': False,
                'delete_permission': True,
                'delete_all_permission': False,
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(
                f'✓ User → {orders_element.name}: создание и управление своими'
            ))

        # Создаем правила доступа для гостя
        self.stdout.write('\nНастройка прав доступа для гостя...')

        # Гость: только чтение товаров
        rule, created = AccessRule.objects.get_or_create(
            role=guest_role,
            business_element=products_element,
            defaults={
                'read_permission': False,
                'read_all_permission': True,
                'create_permission': False,
                'update_permission': False,
                'update_all_permission': False,
                'delete_permission': False,
                'delete_all_permission': False,
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(
                f'✓ Guest → {products_element.name}: только чтение'
            ))

        self.stdout.write('\n' + '='*60)
        self.stdout.write(self.style.SUCCESS('\n✓ Заполнение БД завершено успешно!\n'))
        self.stdout.write('='*60)
        self.stdout.write('\nТестовые учетные записи:')
        self.stdout.write('  • admin@example.com / admin123 (полный доступ)')
        self.stdout.write('  • manager@example.com / manager123 (управление товарами и заказами)')
        self.stdout.write('  • user@example.com / user123 (чтение товаров, свои заказы)')
        self.stdout.write('\n')
