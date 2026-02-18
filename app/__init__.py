from flask import Flask, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_talisman import Talisman
from config import Config

# Inicializar extensiones
db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = "Por favor inicia sesión para acceder."

csrf = CSRFProtect()
# Mock Limiter for E2E testing
class MockLimiter:
    def limit(self, limit_string, *args, **kwargs):
        def decorator(f):
            return f
        return decorator
    def init_app(self, app):
        pass

# limiter = Limiter(key_func=get_remote_address, default_limits=["200 per day", "50 per hour"])
limiter = MockLimiter()
talisman = Talisman()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Iniciar extensiones con la app
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app) # Disabled for E2E
    
    # Configurar Talisman (CSP básica)
    csp = {
        'default-src': [
            '\'self\'',
            'https://cdn.jsdelivr.net',
            'https://cdnjs.cloudflare.com'
        ],
        'img-src': ['\'self\'', 'data:'],
        'script-src': [
            '\'self\'',
            '\'unsafe-inline\'', # Necesario para scripts integrados en plantillas
            'https://cdn.jsdelivr.net',
            'https://cdnjs.cloudflare.com'
        ],
        'style-src': [
            '\'self\'',
            '\'unsafe-inline\'',
            'https://cdn.jsdelivr.net',
            'https://cdnjs.cloudflare.com'
        ]
    }
    talisman.init_app(app, content_security_policy=csp, force_https=False) # force_https=True en producción

    # Contexto de la aplicación para modelos
    with app.app_context():
        from app import models

    # Registro de funciones globales para Jinja2
    app.jinja_env.globals.update(getattr=getattr)

    # Registro de Blueprints
    from app.routes.auth import auth_bp
    app.register_blueprint(auth_bp)

    # Ruta raíz
    @app.route('/')
    def index():
        return redirect(url_for('auth.login'))

    return app