"""
config 프로젝트의 ASGI 엔트리포인트 설정입니다.
`application` 변수로 ASGI callable을 노출합니다.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_asgi_application()
