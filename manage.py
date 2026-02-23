#!/usr/bin/env python
"""Точка входа для управления Django проектом."""
import os
import sys


def main():
    """Запуск административных команд."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'guardian_gate.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Не удалось импортировать Django. Убедитесь, что он установлен и "
            "доступен в PYTHONPATH. Возможно, вы забыли активировать виртуальное окружение?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
