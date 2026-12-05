import os

# Isolated tests must never read or mutate the developer's database.
os.environ['SECRET_KEY'] = 'test-only-secret-key-with-more-than-thirty-two-characters'
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['DEBUG'] = 'True'
os.environ.pop('REDIS_URL', None)

from .settings import *  # noqa: E402,F403

PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
CACHES = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}
