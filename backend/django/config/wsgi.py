"""
config 프로젝트의 WSGI 엔트리포인트 설정입니다.
`application` 변수로 WSGI callable을 노출합니다.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()
