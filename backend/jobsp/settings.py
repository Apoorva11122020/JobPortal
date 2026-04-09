from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# load backend/.env into environment (ensure this runs before using env vars)
load_dotenv(dotenv_path=BASE_DIR / ".env")

# Google OAuth settings (will be None if not set)
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
GOOGLE_OAUTH_REDIRECT_URI = os.getenv(
    "GOOGLE_OAUTH_REDIRECT_URI", "http://localhost:5174/auth/google/callback"
)

# --------------------
# Load .env
# --------------------
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

def get_env(key, default=None, required=False):
    value = os.getenv(key, default)
    if required and value is None:
        raise ImproperlyConfigured(f"Set the {key} environment variable")
    return value

# --------------------
# Core
# --------------------
SECRET_KEY = get_env("SECRET_KEY", required=True)

DEBUG = get_env("DEBUG", "True").lower() in ("1", "true")

ALLOWED_HOSTS = ["localhost", "127.0.0.1"]

# --------------------
# Database (PostgreSQL)
# --------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "peeljobs_dev",   # your DB name
        "USER": "apoor",
        "PASSWORD": "123456",  # must match postgres
        "HOST": "127.0.0.1",
        "PORT": "5432",
    }
}

# --------------------
# Apps
# --------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # third-party
    "corsheaders",
    "rest_framework",
    "django_celery_beat",

    # your apps
    "peeldb",
    "dashboard",
    "search",
    "api",
]

# --------------------
# Middleware
# --------------------
MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]

# --------------------
# URLs / WSGI
# --------------------
ROOT_URLCONF = "jobsp.urls"
WSGI_APPLICATION = "jobsp.wsgi.application"

# --------------------
# Templates
# --------------------
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# --------------------
# Static / Media
# --------------------
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# --------------------
# Auth
# --------------------
AUTH_USER_MODEL = "peeldb.User"

# --------------------
# DRF
# --------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ],
}

# --------------------
# CORS
# --------------------
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:5173",
]

# --------------------
# Timezone
# --------------------
TIME_ZONE = "Asia/Kolkata"
USE_TZ = True

# --------------------
# Email (dev)
# --------------------
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# --------------------
# Celery (basic)
# --------------------
CELERY_BROKER_URL = get_env("CELERY_BROKER_URL", "redis://127.0.0.1:6379/1")

# --------------------
# Default PK
# --------------------
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

HAYSTACK_CONNECTIONS = {
    "default": {
        "ENGINE": "haystack.backends.elasticsearch7_backend.Elasticsearch7SearchEngine",
        "URL": "http://127.0.0.1:9200/",
        "INDEX_NAME": "haystack",
    },
}