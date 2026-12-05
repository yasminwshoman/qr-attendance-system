"""Environment-backed configuration. No production secret is embedded in source."""
import os
from datetime import timedelta


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY')
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = os.environ.get('COOKIE_SECURE') == '1'
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    MAX_CONTENT_LENGTH = 16 * 1024
    UNIVERSITY_EMAIL_DOMAIN = os.environ.get(
        'UNIVERSITY_EMAIL_DOMAIN', '').lower()
