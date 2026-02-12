import os

class Config:
    """Configuración base de la aplicación Flask."""

    SECRET_KEY = os.environ.get("WAPMONEY_SECRET_KEY", "change-me-in-production-wapmoney-secret-key-2024")
    
    # Base de datos
    # SQLite para desarrollo local, PostgreSQL para producción
    if os.environ.get("DATABASE_URL"):
        SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
    else:
        SQLALCHEMY_DATABASE_URI = "sqlite:///wapmoney.db"
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_size": 20,  # Conexiones en el pool
        "pool_recycle": 3600,  # Reciclar conexiones cada hora
        "pool_pre_ping": True,  # Verificar conexiones antes de usar
        "max_overflow": 40,  # Conexiones extras cuando se agota el pool
        "echo": False,  # No loguear SQL en producción
    }
    
    # Cache
    CACHE_TYPE = "simple"
    CACHE_DEFAULT_TIMEOUT = 300
    
    # Rate limiting
    RATELIMIT_STORAGE_URL = os.environ.get("REDIS_URL", "memory://")
    
    # Session
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = 86400 * 30  # 30 días
    # Salt para verificación de licencia (cambiar en despliegue)
    LICENSE_SALT = os.environ.get("WAPMONEY_LICENSE_SALT", "r0m4n-s4lt-2026-!#")


class DevConfig(Config):
    """Configuración de desarrollo (debug activado)."""
    DEBUG = True
    TESTING = False
    SQLALCHEMY_ECHO = False
    SESSION_COOKIE_SECURE = False


class ProdConfig(Config):
    """Configuración de producción."""
    DEBUG = False
    TESTING = False
    SQLALCHEMY_ECHO = False


class TestConfig(Config):
    """Configuración de pruebas."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
