"""
WSGI конфиг для проекта guardian_gate.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'guardian_gate.settings')

application = get_wsgi_application()
