"""
ASGI конфиг для проекта guardian_gate.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'guardian_gate.settings')

application = get_asgi_application()
