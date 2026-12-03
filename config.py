import os
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Variables de entorno: nunca se escriben claves reales en el código
    SECRET_KEY = os.environ.get("SECRET_KEY", "clave-solo-para-desarrollo")
    DATABASE_URL = os.environ.get("DATABASE_URL", "")  # vacío = SQLite local
    SQLITE_PATH = os.environ.get("SQLITE_PATH", os.path.join(BASE_DIR, "petshoplux.db"))
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("FLASK_ENV") == "production"
