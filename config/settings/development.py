from .base import *  # noqa: F401, F403

DEBUG = True

DATABASES = {
    "default": env.db("DATABASE_URL", default="sqlite:///db.sqlite3"),  # noqa: F405
}
