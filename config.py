import os

class Config:
    # Genera una clave segura en producción
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'clave_secreta_desarrollo_ita_123'
    
    # URI de conexión a MySQL
    # Formato: mysql+pymysql://USUARIO:PASSWORD@HOST:PUERTO/NOMBRE_DB
    # CAMBIA 'root' y '' por tu usuario y contraseña de MySQL si son diferentes
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:@localhost:3306/servsocdscita'
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True
    RATELIMIT_ENABLED = True
    
    # Configuración de Seguridad
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10MB máximo por subida
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = False  # Cambiar a True en producción con HTTPS
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # Configuración para evitar errores de "Lost connection" en MySQL
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_recycle": 280,
        "pool_pre_ping": True,
    }