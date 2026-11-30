import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'orderflow-secret-key-2024')
    SESSION_COOKIE_NAME = 'orderflow_session'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = 86400 * 7  # 7 days
    SESSION_PERMANENT = True
