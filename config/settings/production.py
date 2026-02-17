from .base import *  # noqa: F401, F403

DEBUG = False
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS")  # noqa: F405

# Security
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_AGE = 900  # 15 minutes for HIPAA
SESSION_EXPIRE_AT_BROWSER_CLOSE = True

# Database with SSL
DATABASES = {
    "default": {
        **env.db("DATABASE_URL"),  # noqa: F405
        "OPTIONS": {
            "sslmode": "verify-full",
        },
    }
}

# Celery SSL
CELERY_BROKER_USE_SSL = {"ssl_cert_reqs": "CERT_REQUIRED"}

# HIPAA middleware
MIDDLEWARE += [  # noqa: F405
    "claim_analyzer.middleware.audit.PHIAuditMiddleware",
    "claim_analyzer.middleware.phi_filter.PHIFilterMiddleware",
]
