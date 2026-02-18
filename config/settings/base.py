import os
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, False),
    DJANGO_ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
)

env_file = BASE_DIR / ".env"
if env_file.exists():
    env.read_env(str(env_file))

SECRET_KEY = env("DJANGO_SECRET_KEY", default="insecure-dev-key-change-in-production")
DEBUG = env("DJANGO_DEBUG")
ALLOWED_HOSTS = env("DJANGO_ALLOWED_HOSTS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "django_filters",
    "auditlog",
    # Local
    "claim_analyzer",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "auditlog.middleware.AuditlogMiddleware",
]

ROOT_URLCONF = "config.urls"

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

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": env.db("DATABASE_URL", default="sqlite:///db.sqlite3"),
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Django REST Framework
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 50,
}

# Celery
CELERY_BROKER_URL = env("REDIS_URL", default="redis://localhost:6379/0")
CELERY_RESULT_BACKEND = "django-db"
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = "UTC"

# Field encryption key
FIELD_ENCRYPTION_KEY = env(
    "FIELD_ENCRYPTION_KEY",
    default="not-a-real-key-replace-in-production",
)

# Claim Analyzer settings
CLAIM_ANALYZER_CLAIMMD_API_BASE_URL = env(
    "CLAIMMD_API_BASE_URL", default="https://svc.claim.md"
)
CLAIM_ANALYZER_CLAIMMD_ACCOUNT_KEY = env("CLAIMMD_ACCOUNT_KEY", default="")
CLAIM_ANALYZER_CLAIMMD_RATE_LIMIT = env.int("CLAIMMD_RATE_LIMIT", default=100)

CLAIM_ANALYZER_CLAUDE_API_KEY = env("CLAUDE_API_KEY", default="")
CLAIM_ANALYZER_CLAUDE_MODEL = env("CLAUDE_MODEL", default="claude-sonnet-4-20250514")
CLAIM_ANALYZER_CLAUDE_HEALTHCARE_ENABLED = env.bool(
    "CLAUDE_HEALTHCARE_ENABLED", default=False
)

CLAIM_ANALYZER_ENCRYPTION_KEY = FIELD_ENCRYPTION_KEY

# LLM Provider settings (provider-agnostic)
CLAIM_ANALYZER_LLM_PROVIDER = env("LLM_PROVIDER", default="anthropic")
CLAIM_ANALYZER_LLM_API_KEY = env("LLM_API_KEY", default="")
CLAIM_ANALYZER_LLM_MODEL = env("LLM_MODEL", default="")
CLAIM_ANALYZER_LLM_BASE_URL = env("LLM_BASE_URL", default="")
CLAIM_ANALYZER_LLM_ENABLED = env.bool("LLM_ENABLED", default=False)

CLAIM_ANALYZER_VALIDATION_PIPELINE = [
    "claim_analyzer.validators.rule_based.completeness.CompletenessValidator",
    "claim_analyzer.validators.rule_based.npi.NPIValidator",
    "claim_analyzer.validators.rule_based.subscriber.SubscriberIDValidator",
    "claim_analyzer.validators.rule_based.demographics.DemographicsValidator",
    "claim_analyzer.validators.rule_based.coding.CodingValidator",
    "claim_analyzer.validators.rule_based.monetary.MonetaryValidator",
    "claim_analyzer.validators.rule_based.duplicate.DuplicateValidator",
    "claim_analyzer.validators.rule_based.timely_filing.TimelyFilingValidator",
]

CLAIM_ANALYZER_AI_VALIDATION_PIPELINE = [
    "claim_analyzer.validators.ai_powered.code_validation.CodeValidationAI",
    "claim_analyzer.validators.ai_powered.coverage_check.CoverageCheckAI",
    "claim_analyzer.validators.ai_powered.prior_auth.PriorAuthAI",
]

CLAIM_ANALYZER_POLLING_INTERVAL_SECONDS = env.int("POLLING_INTERVAL_SECONDS", default=300)
CLAIM_ANALYZER_REJECTION_ANALYSIS_LOOKBACK_DAYS = env.int(
    "REJECTION_ANALYSIS_LOOKBACK_DAYS", default=90
)
