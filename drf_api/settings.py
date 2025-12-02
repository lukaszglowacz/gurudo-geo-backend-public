import os
from pathlib import Path
from datetime import timedelta
import dj_database_url


# Base directory of the Django project
BASE_DIR = Path(__file__).resolve().parent.parent

# Primary key for the Django project and secret key for cryptographic signing
SECRET_KEY = os.environ.get("SECRET_KEY")

# Debug mode setting
DEBUG = False

# Allowed hosts for the Django project
ALLOWED_HOSTS = [
    "api040725.gurudo.se",
    "app.gurudo.se",
    "localhost:5173",
]

# Application definition
INSTALLED_APPS = [
    # Default Django apps
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Third-party apps
    "storages",
    "rest_framework",
    "django_filters",
    "dj_rest_auth.registration",
    "corsheaders",

    # Local apps
    "accounts",
    "profiles",
    "company_profiles",
    "workplace",
    "livesession",
    "worksession",
    "employee",
    "password_reset",
    "contact",
    "subscription",
    "orders",
    "serverstatus",
]

# Static files and media files settings
STATIC_URL = "/static/"
DEFAULT_FILE_STORAGE = "storages.backends.s3boto3.S3Boto3Storage"

AWS_ACCESS_KEY_ID = os.getenv("DO_SPACES_KEY")
AWS_SECRET_ACCESS_KEY = os.getenv("DO_SPACES_SECRET")
AWS_STORAGE_BUCKET_NAME = os.getenv("AWS_STORAGE_BUCKET_NAME")
AWS_S3_ENDPOINT_URL = os.getenv("AWS_S3_ENDPOINT_URL")
AWS_S3_REGION_NAME = os.getenv("AWS_S3_REGION_NAME")
AWS_QUERYSTRING_AUTH = False
AWS_DEFAULT_ACL = "public-read"

MEDIA_URL = f"{AWS_S3_ENDPOINT_URL}/{AWS_STORAGE_BUCKET_NAME}/"

# Database configuration
# In production, the connection is taken from the DATABASE_URL environment variable.
DATABASES = {
    "default": dj_database_url.config(
        default=os.environ.get(
            "DATABASE_URL",
            "postgresql://USER:PASSWORD@HOST:PORT/DB_NAME",
        ),
        conn_max_age=600,
        ssl_require=True,
    )
}

# Simple JWT settings and REST framework settings
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=5),
    "REFRESH_TOKEN_LIFETIME": timedelta(hours=12),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
}

# CORS settings
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOWED_ORIGINS = [
    "https://app.gurudo.se",
    "https://api040725.gurudo.se",
    "http://localhost:5173",
]
CORS_ALLOW_HEADERS = [
    "accept",
    "authorization",
    "content-type",
    "origin",
    "x-csrftoken",
    "x-requested-with",
]
CORS_ALLOW_METHODS = [
    "DELETE",
    "GET",
    "OPTIONS",
    "PATCH",
    "POST",
    "PUT",
]

# Custom user model
AUTH_USER_MODEL = "accounts.CustomUser"

# Authentication backends
LOGIN_REDIRECT_URL = "/admin/"

# Static files settings
STATIC_ROOT = os.path.join(BASE_DIR, "staticfiles")
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

# Middleware configuration
MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# URL configuration
ROOT_URLCONF = "drf_api.urls"

# Template configuration
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [os.path.join(BASE_DIR, "templates")],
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

# WSGI application configuration
WSGI_APPLICATION = "drf_api.wsgi.application"

# Session and CSRF cookie settings
SESSION_COOKIE_SAMESITE = "None"
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SAMESITE = "None"
CSRF_COOKIE_SECURE = True
CSRF_TRUSTED_ORIGINS = [
    "https://app.gurudo.se",
    "https://api040725.gurudo.se",
    "http://localhost:5173",
]

# Session engine configuration
SESSION_ENGINE = "django.contrib.sessions.backends.db"

# Password validation settings
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Email backend configuration
EMAIL_BACKEND = "email_backend.graph_email_backend.GraphEmailBackend"

# Logging configuration
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "DEBUG",
    },
}

# Security settings
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_SSL_REDIRECT = True

# Additional settings
DEFAULT_FROM_EMAIL = "support@gurudo.se"
FRONTEND_URL = "https://app.gurudo.se"
LANGUAGE_CODE = "sv"
TIME_ZONE = "Europe/Stockholm"
USE_I18N = USE_L10N = USE_TZ = True

# Stripe settings
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY")
STRIPE_PUBLISHABLE_KEY = os.getenv("STRIPE_PUBLISHABLE_KEY")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET")
STRIPE_TIRED_PRICE_ID = os.getenv("TIRED_PRICE_ID")

# Klaviyo settings
KLAVIYO_PRIVATE_API_KEY = os.getenv("KLAVIYO_PRIVATE_API_KEY")
KLAVIYO_LIST_ID = os.getenv("KLAVIYO_LIST_ID")
KLAVIYO_DELETED_LIST_ID = os.getenv("KLAVIYO_DELETED_LIST_ID")
KLAVIYO_GURUDO_APP_USERS = os.getenv("KLAVIYO_GURUDO_APP_USERS")

# Trial period settings
TRIAL_DAYS = int(os.getenv("TRIAL_DAYS", 14))


def apply_debug_settings():
    """
    Apply development-friendly overrides when DEBUG is enabled.

    - Switch database to SQLite.
    - Restrict allowed hosts to localhost.
    - Relax CORS/CSRF settings for local development.
    - Disable HTTPS-only cookies and SSL redirect.
    """
    global DATABASES, ALLOWED_HOSTS, CORS_ALLOWED_ORIGINS, CSRF_TRUSTED_ORIGINS
    global SESSION_COOKIE_SECURE, CSRF_COOKIE_SECURE
    global SESSION_COOKIE_SAMESITE, CSRF_COOKIE_SAMESITE
    global SECURE_SSL_REDIRECT, FRONTEND_URL

    if DEBUG:
        DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": BASE_DIR / "db.sqlite3",
            }
        }

        # Local hosts and frontend
        ALLOWED_HOSTS = ["localhost", "127.0.0.1"]
        FRONTEND_URL = "http://localhost:5173"

        # Local CORS/CSRF settings
        CORS_ALLOWED_ORIGINS = [
            "http://localhost:5173",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        ]
        CSRF_TRUSTED_ORIGINS = CORS_ALLOWED_ORIGINS

        # Cookie security relaxed for local development
        SESSION_COOKIE_SECURE = False
        CSRF_COOKIE_SECURE = False
        SESSION_COOKIE_SAMESITE = "Lax"
        CSRF_COOKIE_SAMESITE = "Lax"

        # SSL redirect disabled in debug
        SECURE_SSL_REDIRECT = False


apply_debug_settings()
