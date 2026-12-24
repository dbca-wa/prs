import logging
import os
import sys
import tomllib
from pathlib import Path
from zoneinfo import ZoneInfo

import dj_database_url
from dbca_utils.utils import env
from django.core.exceptions import DisallowedHost, ImproperlyConfigured
from django.db.utils import OperationalError
from redis.exceptions import ConnectionError, TimeoutError

# Project paths
# Build paths inside the project like this: os.path.join(BASE_DIR, ...)
BASE_DIR = str(Path(__file__).resolve().parents[1])
PROJECT_DIR = str(Path(__file__).resolve().parents[0])
# Add PROJECT_DIR to the system path.
sys.path.insert(0, PROJECT_DIR)

# Application definition
DEBUG = env("DEBUG", False)
SECRET_KEY = env("SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "insecure-local-development-only"
    else:
        # Fail safe:
        raise ImproperlyConfigured("The SECRET_KEY environment variable must be set when DEBUG is False.")
# Fail safe: cookies are only sent over HTTPS unless explicitly disabled
# (e.g. for a local development server running on plain HTTP).
CSRF_COOKIE_SECURE = env("CSRF_COOKIE_SECURE", not DEBUG)
CSRF_COOKIE_NAME = env("CSRF_COOKIE_NAME", "prs_csrftoken")
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS", "http://127.0.0.1").split(",")
SESSION_COOKIE_SECURE = env("SESSION_COOKIE_SECURE", not DEBUG)
SESSION_COOKIE_NAME = env("SESSION_COOKIE_NAME", "prs_sessionid")
if not DEBUG:
    ALLOWED_HOSTS = env("ALLOWED_HOSTS", "localhost").split(",")
else:
    ALLOWED_HOSTS = ["*"]
INTERNAL_IPS = ["127.0.0.1", "::1"]

# Transport security
# TLS is terminated upstream of the application, so trust the scheme reported
# by the proxy when deciding whether a request is secure.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# Only enable the redirect below once the terminating proxy is known to send
# X-Forwarded-Proto, otherwise requests are redirected in a loop.
SECURE_SSL_REDIRECT = env("SECURE_SSL_REDIRECT", False)
ROOT_URLCONF = "prs.urls"
WSGI_APPLICATION = "prs.wsgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        # Use whitenoise to add compression and caching support for static files.
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# Assume Azure blob storage is used for media uploads, unless explicitly set as local storage.
LOCAL_MEDIA_STORAGE = env("LOCAL_MEDIA_STORAGE", False)
if LOCAL_MEDIA_STORAGE:
    MEDIA_ROOT = os.path.join(BASE_DIR, "media")
    # Ensure that the local media directory exists.
    if not os.path.exists(MEDIA_ROOT):
        os.makedirs(MEDIA_ROOT)
else:
    STORAGES["default"] = {
        "BACKEND": "storages.backends.azure_storage.AzureStorage",
    }
    AZURE_ACCOUNT_NAME = env("AZURE_ACCOUNT_NAME", "name")
    AZURE_ACCOUNT_KEY = env("AZURE_ACCOUNT_KEY", "key")
    AZURE_CONTAINER = env("AZURE_CONTAINER", "container")
    AZURE_URL_EXPIRATION_SECS = env("AZURE_URL_EXPIRATION_SECS", 3600)  # Default one hour.

# PRS may deploy its own instance of Geoserver.
PRS_LAYER_NAME = env("PRS_LAYER_NAME", "")
GEOCODER_URL = env("GEOCODER_URL", "")
GEOSERVER_URL = env("GEOSERVER_URL", "")
SSO_USERNAME = env("SSO_USERNAME", "username")
SSO_PASSWORD = env("SSO_PASSWORD", "password")
CADASTRE_LAYER_NAME = env("CADASTRE_LAYER_NAME", "cadastre")

INSTALLED_APPS = (
    "whitenoise.runserver_nostatic",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.gis",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.postgres",
    "django.contrib.staticfiles",
    "django_extensions",
    "taggit",
    "reversion",
    "crispy_forms",
    "crispy_bootstrap5",
    "webtemplate_dbca",
    "django_tasks",
    "django_tasks_db",
    "referral",
    "reports",
    "harvester",
    "indexer",
)
MIDDLEWARE = [
    "prs.middleware.HealthCheckMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "reversion.middleware.RevisionMiddleware",
    "crum.CurrentRequestUserMiddleware",
    "dbca_utils.middleware.SSOLoginMiddleware",
    "prs.middleware.PrsMiddleware",
]
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [
            os.path.join(PROJECT_DIR, "templates"),
        ],
        "APP_DIRS": True,
        "OPTIONS": {
            "debug": DEBUG,
            "context_processors": [
                "django.contrib.auth.context_processors.auth",
                "django.template.context_processors.debug",
                "django.template.context_processors.i18n",
                "django.template.context_processors.media",
                "django.template.context_processors.static",
                "django.template.context_processors.tz",
                "django.template.context_processors.request",
                "django.template.context_processors.csrf",
                "django.contrib.messages.context_processors.messages",
                "prs.context_processors.template_context",
            ],
        },
    }
]
MANAGERS = (("Sean Walsh", "sean.walsh@dbca.wa.gov.au"),)
LOGIN_URL = "/login/"
LOGIN_REDIRECT_URL = "/"
APPLICATION_TITLE = "Planning Referral System"
APPLICATION_ACRONYM = "PRS"
pyproject = open(os.path.join(BASE_DIR, "pyproject.toml"), "rb")
project = tomllib.load(pyproject)
pyproject.close()
APPLICATION_VERSION_NO = project["project"]["version"]
APPLICATION_ALERTS_EMAIL = "PRS-Alerts@dbca.wa.gov.au"
SITE_URL = env("SITE_URL", "localhost")
PRS_USER_GROUP = env("PRS_USER_GROUP", "PRS user")
PRS_POWER_USER_GROUP = env("PRS_PWUSER_GROUP", "PRS power user")
# Uploads are validated server-side by filename extension and by sniffed file
# content (see referral.utils.validate_uploaded_file). The Content-Type header
# sent by the browser is never trusted, because the client controls it.
ALLOWED_UPLOAD_EXTENSIONS = [
    "csv",
    "doc",
    "docx",
    "gif",
    "jpeg",
    "jpg",
    "msg",
    "pdf",
    "png",
    "qgs",
    "tif",
    "tiff",
    "txt",
    "xls",
    "xlsx",
    "xml",
    "zip",
]
# Maximum size of a single uploaded file, in bytes (50 MiB). Uploads are read
# into memory in places (e.g. search indexing), so an unbounded upload can
# exhaust a web or task worker.
MAX_UPLOAD_SIZE_BYTES = env("MAX_UPLOAD_SIZE_BYTES", 52428800)
# Maximum size a zip archive may expand to, in bytes (500 MiB). Guards against
# zip bombs being expanded in memory by the shapefile parser.
MAX_UPLOAD_UNCOMPRESSED_BYTES = env("MAX_UPLOAD_UNCOMPRESSED_BYTES", 524288000)

# Timeouts (in seconds) for outbound HTTP requests, so a slow or unresponsive
# upstream service cannot tie up a web or task worker indefinitely.
HTTP_CONNECT_TIMEOUT = env("HTTP_CONNECT_TIMEOUT", 5)
HTTP_READ_TIMEOUT = env("HTTP_READ_TIMEOUT", 20)
HTTP_TIMEOUT = (HTTP_CONNECT_TIMEOUT, HTTP_READ_TIMEOUT)

# Caching config
REDIS_CACHE_HOST = env("REDIS_CACHE_HOST", "")
REDIS_CACHE_PASSWORD = env("REDIS_CACHE_PASSWORD", "")
VALKEY_CACHE_HOST = env("VALKEY_CACHE_HOST", None)
if REDIS_CACHE_HOST:
    # Django passes OPTIONS straight through to redis-py's
    # ConnectionPool.from_url(), so option names must be redis-py
    # (lowercase) connection keyword arguments.
    cache_options = {
        "socket_connect_timeout": 5,  # seconds
        "socket_timeout": 5,  # seconds
    }
    if REDIS_CACHE_PASSWORD:
        cache_options["password"] = REDIS_CACHE_PASSWORD
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_CACHE_HOST,
            "OPTIONS": cache_options,
        }
    }
elif VALKEY_CACHE_HOST:
    CACHES = {
        "default": {
            "BACKEND": "django_valkey.cache.ValkeyCache",
            "LOCATION": VALKEY_CACHE_HOST,
            "OPTIONS": {
                "SOCKET_CONNECT_TIMEOUT": 5,  # seconds
                "SOCKET_TIMEOUT": 5,  # seconds
            },
        }
    }
else:
    # Don't cache if we don't have a cache server configured.
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.dummy.DummyCache",
        }
    }
API_RESPONSE_CACHE_SECONDS = env("API_RESPONSE_CACHE_SECONDS", 60)

# Email settings
EMAIL_HOST = env("EMAIL_HOST", "email.host")
EMAIL_PORT = env("EMAIL_PORT", 25)
REFERRAL_EMAIL_HOST = env("REFERRAL_EMAIL_HOST", "host")
REFERRAL_EMAIL_USER = env("REFERRAL_EMAIL_USER", "referrals")
REFERRAL_EMAIL_PASSWORD = env("REFERRAL_EMAIL_PASSWORD", "password")
REFERRAL_ASSIGNEE_FALLBACK = env("REFERRAL_ASSIGNEE_FALLBACK", "admin")
# Whitelist of sender emails (only harvest referrals sent by these):
PLANNING_EMAILS = env("PLANNING_EMAILS", "referrals@dplh.wa.gov.au").split(",")
# Whitelist of receiving mailboxes (only harvest referrals sent to these):
ASSESSOR_EMAILS = env("ASSESSOR_EMAILS", "").split(",")

# Database configuration
DATABASES = {
    # Defined in the DATABASE_URL env variable.
    "default": dj_database_url.config(),
}

DATABASES["default"]["TIME_ZONE"] = "Australia/Perth"
# Use PostgreSQL connection pool if using that DB engine (use ConnectionPool defaults).
if "ENGINE" in DATABASES["default"] and any(eng in DATABASES["default"]["ENGINE"] for eng in ["postgresql", "postgis"]):
    if "OPTIONS" in DATABASES["default"]:
        DATABASES["default"]["OPTIONS"]["pool"] = True
    else:
        DATABASES["default"]["OPTIONS"] = {"pool": True}

# Internationalization
TIME_ZONE = "Australia/Perth"
TZ = ZoneInfo(TIME_ZONE)
USE_TZ = True
USE_I18N = False
# Sensible AU date input formats
DATE_INPUT_FORMATS = (
    "%d/%m/%Y",
    "%d/%m/%y",
    "%d-%m-%Y",
    "%d-%m-%y",
    "%d %b %Y",
    "%d %b, %Y",
    "%d %B %Y",
    "%d %B, %Y",
    "%Y-%m-%d",  # Needed for form validation.
)

# Static files (CSS, JavaScript, Images)
STATIC_ROOT = os.path.join(BASE_DIR, "staticfiles")
STATIC_URL = "/static/"
STATICFILES_DIRS = (os.path.join(BASE_DIR, "prs", "static"),)
WHITENOISE_ROOT = STATIC_ROOT

# Media uploads
MEDIA_URL = "/media/"

# This is required to add context variables to all templates:
STATIC_CONTEXT_VARS = {}

# Logging settings - log to stdout
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{asctime} {levelname} {name} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
            "stream": sys.stdout,
            "level": "WARNING",
        },
        "harvester": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
            "stream": sys.stdout,
            "level": "INFO",
        },
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": "ERROR",
        },
        "harvester": {
            "handlers": ["harvester"],
            "level": "INFO",
        },
        # Set the logging level for all azure-* libraries (the azure-storage-blob library uses this one).
        # Reference: https://learn.microsoft.com/en-us/azure/developer/python/sdk/azure-sdk-logging
        "azure": {
            "handlers": ["console"],
            "level": "ERROR",
        },
        # Suppress noisy ERROR logs from extract_msg. The application catches the
        # resulting exceptions (e.g. UnicodeDecodeError) and logs its own WARNING.
        "extract_msg": {
            "level": "CRITICAL",
        },
    },
}

# django-crispy-forms config
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# Typesense config
TYPESENSE_API_KEY = env("TYPESENSE_API_KEY", "PlaceholderAPIKey")
TYPESENSE_HOST = env("TYPESENSE_HOST", "localhost")
TYPESENSE_PORT = env("TYPESENSE_PORT", 8108)
TYPESENSE_PROTOCOL = env("TYPESENSE_PROTOCOL", "http")
TYPESENSE_CONN_TIMEOUT = env("TYPESENSE_CONN_TIMEOUT", 2)

# Async task config (django-tasks + django_tasks_db backend)
TASKS = {"default": {"BACKEND": "django_tasks_db.DatabaseBackend", "QUEUES": ["default"]}}


def sentry_excluded_exceptions(event, hint):
    """Exclude defined class(es) of Exception from being reported to Sentry.
    These exception classes are generally related to operational or configuration issues,
    and they are not errors that we want to capture.
    https://docs.sentry.io/platforms/python/configuration/filtering/#filtering-error-events
    """
    exc_info = hint.get("exc_info")
    if not exc_info:
        return event

    exc_type, _, _ = exc_info

    # Ignored exception classes:
    # Ignore normal client disconnects
    # Exclude exceptions related to host requests not in ALLOWED_HOSTS.
    # Exclude database-related errors (connection error, timeout, DNS failure, etc.)
    if issubclass(exc_type, (ConnectionError, TimeoutError, DisallowedHost, OperationalError)):
        return None

    return event


# Sentry config
SENTRY_DSN = env("SENTRY_DSN", None)
SENTRY_SAMPLE_RATE = env("SENTRY_SAMPLE_RATE", 1.0)  # Error sampling rate
SENTRY_TRANSACTION_SAMPLE_RATE = env("SENTRY_TRANSACTION_SAMPLE_RATE", 0.0)  # Transaction sampling
SENTRY_ENVIRONMENT = env("SENTRY_ENVIRONMENT", None)
if SENTRY_DSN and SENTRY_ENVIRONMENT:
    import sentry_sdk
    from sentry_sdk.integrations.django import DjangoIntegration
    from sentry_sdk.integrations.logging import LoggingIntegration

    sentry_sdk.init(
        dsn=SENTRY_DSN,
        sample_rate=SENTRY_SAMPLE_RATE,
        traces_sample_rate=SENTRY_TRANSACTION_SAMPLE_RATE,
        environment=SENTRY_ENVIRONMENT,
        release=APPLICATION_VERSION_NO,
        before_send=sentry_excluded_exceptions,
        integrations=[
            DjangoIntegration(cache_spans=True),
            LoggingIntegration(
                breadcrumb_level=logging.WARNING,
                event_level=logging.ERROR,
            ),
        ],
    )

# Sentry crons
SENTRY_CRON_HARVEST_EMAIL = env("SENTRY_CRON_HARVEST_EMAIL", None)
