
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

csrf = CSRFProtect()

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri="memory://",
    default_limits=[]
)


def create_app():
    app = Flask(__name__)

    secret_key = os.getenv("FLASK_SECRET_KEY")

    if not secret_key:
        raise RuntimeError("FLASK_SECRET_KEY is missing from .env")

    app.config.update(
        SECRET_KEY=secret_key,
        WTF_CSRF_ENABLED=True,
        WTF_CSRF_TIME_LIMIT=3600,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=False
    )

    csrf.init_app(app)
    limiter.init_app(app)

    from app.routes.main import main_bp
    app.register_blueprint(main_bp)

    return app
