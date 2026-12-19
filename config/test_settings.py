import os, sys, secrets

if "test" not in sys.argv:
    raise RuntimeError("Only available to manage.py test")
os.environ.setdefault("SECRET_KEY", secrets.token_urlsafe(64))
from .settings import *

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
