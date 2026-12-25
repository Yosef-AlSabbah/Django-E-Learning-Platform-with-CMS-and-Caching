"""Settings for the educa project.

Everything that differs between installations comes from environment variables
or a local ``.env`` file. See ``.env.example`` and the README for the list.
"""

import sys
from importlib.util import find_spec
from pathlib import Path

import environ
from django.core.exceptions import ImproperlyConfigured
from django.urls import reverse_lazy

BASE_DIR = Path(__file__).resolve().parent.parent
TESTING = len(sys.argv) > 1 and sys.argv[1] == 'test'

env = environ.Env()
env.read_env(BASE_DIR / '.env')

# Security

DEBUG = env.bool('DEBUG', default=False)

# Published in the git history of this project, so never safe outside a laptop.
PUBLIC_SECRET_KEY = 'django-insecure-5l&9j*&toft2h@*p+eiw#6l(21e*h-w0qsags^#j@bqneg4$y4'  # noqa: S105
SECRET_KEY = env.str('SECRET_KEY', default='') or (PUBLIC_SECRET_KEY if DEBUG or TESTING else '')
if not DEBUG and not TESTING and SECRET_KEY in ('', PUBLIC_SECRET_KEY):
    raise ImproperlyConfigured(
        'Set SECRET_KEY to a private random value, or DEBUG=True to try the project '
        'locally (cp .env.example .env does that).'
    )

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=[])
CSRF_TRUSTED_ORIGINS = env.list('CSRF_TRUSTED_ORIGINS', default=[])

# What pages may load. Scripts only come from this site, so text that slipped
# past the cleaning of lessons still could not run.
CONTENT_SECURITY_POLICY = {
    'default-src': "'self'",
    'script-src': "'self' 'inline-speculation-rules'",
    'style-src': "'self' 'unsafe-inline'",
    'img-src': "'self' data: https: http:",
    'media-src': "'self' https: http:",
    'frame-src': 'https://www.youtube-nocookie.com https://player.vimeo.com',
    'object-src': "'none'",
    'base-uri': "'none'",
    'form-action': "'self'",
    'frame-ancestors': "'none'",
}

# Set HTTPS=True once the site is served over HTTPS.
HTTPS = env.bool('HTTPS', default=False)
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = SECURE_SSL_REDIRECT = HTTPS
SECURE_HSTS_SECONDS = env.int('HSTS_SECONDS', default=0)
BEHIND_PROXY = env.bool('BEHIND_PROXY', default=False)
if BEHIND_PROXY:
    # Only behind a proxy that always sets this header itself.
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Applications

INSTALLED_APPS = [
    'daphne',
    'courses.apps.CoursesConfig',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'whitenoise.runserver_nostatic',
    'django.contrib.staticfiles',
    'students.apps.StudentsConfig',
    'chat.apps.ChatConfig',
    'quizzes.apps.QuizzesConfig',
    'community.apps.CommunityConfig',
    'accounts.apps.AccountsConfig',
    'rest_framework',
    'rest_framework.authtoken',
    'drf_spectacular',
    'drf_spectacular_sidecar',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'educa.middleware.CompressPagesMiddleware',
    'educa.middleware.ContentSecurityPolicyMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

SITE_NAME = env.str('SITE_NAME', default='Educa')

ROOT_URLCONF = 'educa.urls'
WSGI_APPLICATION = 'educa.wsgi.application'
ASGI_APPLICATION = 'educa.asgi.application'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'educa.context_processors.site',
            ],
        },
    },
]

# Database: SQLite unless DATABASE_URL names another one.

DATABASES = {'default': env.db_url('DATABASE_URL', default=f'sqlite:///{BASE_DIR / "db.sqlite3"}')}
if DATABASES['default']['ENGINE'].endswith('postgresql'):
    # Every request runs in its own thread, so without a pool each one would
    # open a new connection.
    DATABASES['default'].setdefault('OPTIONS', {}).setdefault(
        'pool', {'min_size': 1, 'max_size': env.int('DATABASE_POOL_SIZE', default=10)}
    )
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Cache and chat. Redis is needed as soon as more than one process serves the
# site; without it, a single process keeps both in its own memory.

REDIS_URL = '' if TESTING else env.str('REDIS_URL', default='')
if REDIS_URL:
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.redis.RedisCache',
            'LOCATION': REDIS_URL,
        }
    }
    CHANNEL_LAYERS = {
        'default': {
            'BACKEND': 'channels_redis.core.RedisChannelLayer',
            'CONFIG': {'hosts': [REDIS_URL]},
        }
    }
    # Saves a query on every page. Only with a cache that all processes share:
    # otherwise signing out in one process would not reach the others.
    SESSION_ENGINE = 'django.contrib.sessions.backends.cached_db'
else:
    CACHES = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}
    CHANNEL_LAYERS = {'default': {'BACKEND': 'channels.layers.InMemoryChannelLayer'}}

# Accounts

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]
AUTHENTICATION_BACKENDS = ['accounts.backends.LimitedModelBackend']
# Off: administrators choose instructors by adding them to the Instructors group.
INSTRUCTOR_SELF_SIGNUP = env.bool('INSTRUCTOR_SELF_SIGNUP', default=False)
LOGIN_REDIRECT_URL = reverse_lazy('student_course_list')

if TESTING:
    # Cheap password hashes keep the tests fast.
    PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']

# E-mail, for password resets. Printed on the console unless EMAIL_URL is set.

vars().update(env.email_url('EMAIL_URL', default='consolemail://'))
DEFAULT_FROM_EMAIL = env.str('DEFAULT_FROM_EMAIL', default='webmaster@localhost')

# Language and time

LANGUAGE_CODE = 'en'
TIME_ZONE = env.str('TIME_ZONE', default='UTC')
LANGUAGES = [('en', 'English'), ('ar', 'العربية')]
LOCALE_PATHS = [BASE_DIR / 'locale']
USE_I18N = True
USE_TZ = True

# Static files and uploads

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
if not DEBUG and not TESTING:
    STORAGES = {
        'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
    }

MEDIA_URL = 'media/'
MEDIA_ROOT = env.path('MEDIA_ROOT', default=str(BASE_DIR / 'media'))()

# Largest accepted uploads, in bytes.
MAX_IMAGE_UPLOAD_SIZE = env.int('MAX_IMAGE_UPLOAD_MB', default=5) * 1024 * 1024
MAX_FILE_UPLOAD_SIZE = env.int('MAX_FILE_UPLOAD_MB', default=50) * 1024 * 1024

# API

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.BasicAuthentication',
    ],
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.DjangoModelPermissionsOrAnonReadOnly',
    ],
}

SPECTACULAR_SETTINGS = {
    'TITLE': f'{SITE_NAME} API',
    'DESCRIPTION': 'Browse courses, enrol, read lessons and keep track of progress.',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    # The documentation page works offline, without a CDN.
    'SWAGGER_UI_DIST': 'SIDECAR',
    'SWAGGER_UI_FAVICON_HREF': 'SIDECAR',
}

# Development tools from requirements-dev.txt.

INTERNAL_IPS = ['127.0.0.1']
DEBUG_TOOLBAR = DEBUG and not TESTING and env.bool('DEBUG_TOOLBAR', default=False)
if DEBUG_TOOLBAR:
    INSTALLED_APPS.append('debug_toolbar')
    MIDDLEWARE.insert(2, 'debug_toolbar.middleware.DebugToolbarMiddleware')
if DEBUG and REDIS_URL and find_spec('redisboard'):
    INSTALLED_APPS.append('redisboard')

LOG_LEVEL = 'CRITICAL' if TESTING else env.str('LOG_LEVEL', default='WARNING')
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': LOG_LEVEL},
    'loggers': {'django.request': {'level': 'CRITICAL'}} if TESTING else {},
}
