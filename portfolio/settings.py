from pathlib import Path
from decouple import config, Csv
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY', default='django-insecure-change-me-in-production-please')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='*', cast=Csv())

# ── Domaine principal (SEO) ──────────────────────────────────────────
# Ex. SITE_DOMAIN=innocentatcha.com (sans https://, sans www). Une fois défini :
# URL canoniques, sitemap et données structurées pointent vers https://<domaine>,
# et www.<domaine> + l'URL *.vercel.app de production redirigent en 301 vers lui.
# Vide (domaine pas encore acheté) : le site répond sur l'hôte demandé, sans redirection.
SITE_DOMAIN = config('SITE_DOMAIN', default='').strip().lower().removeprefix('www.')
SITE_URL = f'https://{SITE_DOMAIN}' if SITE_DOMAIN else ''
if SITE_DOMAIN and '*' not in ALLOWED_HOSTS:
    ALLOWED_HOSTS += [SITE_DOMAIN, f'www.{SITE_DOMAIN}', '.vercel.app']

INSTALLED_APPS = [
    # Avant django.contrib.admin : champs traduits (titre_fr / titre_en) en onglets dans l'admin.
    'modeltranslation',
    'jazzmin',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    # Après staticfiles : sinon le collectstatic de cloudinary_storage remplace celui de
    # Django et ne copie aucun fichier (les statiques restent servis par WhiteNoise).
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',
    'cloudinary_storage',
    'rest_framework',
    'corsheaders',
    'cloudinary',
    'core',
]

MIDDLEWARE = [
    # Avant SecurityMiddleware : une seule redirection 301 vers https://<domaine>.
    'core.middleware.CanonicalDomainMiddleware',
    'django.middleware.security.SecurityMiddleware',
    # Envoi de plus de 4 Mo : erreur 413 lisible, avant la limite brute de Vercel (4,5 Mo).
    'core.middleware.RequestTooLargeMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    # Langue lue dans l'URL (/fr/, /en/) ; « / » redirige selon le cookie puis Accept-Language.
    'django.middleware.locale.LocaleMiddleware',
    'core.middleware.RememberLanguageMiddleware',
    'core.middleware.AdminInFrenchMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'portfolio.urls'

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
            ],
        },
    },
]

WSGI_APPLICATION = 'portfolio.wsgi.application'

# Base de données — DATABASE_URL prioritaire (Neon/Supabase/etc.), SQLite en fallback
_DATABASE_URL = config('DATABASE_URL', default=None)
if _DATABASE_URL:
    DATABASES = {
        'default': dj_database_url.parse(_DATABASE_URL, conn_max_age=600, ssl_require=True)
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ── Langues ──────────────────────────────────────────────────────────
# Site public sous /fr/ et /en/ (i18n_patterns) ; l'admin, /sitemap.xml et /robots.txt
# restent sans préfixe. Textes fixes : locale/en/LC_MESSAGES/django.po, compilé en .mo
# (versionné : gettext n'existe pas au build Vercel). Contenus de l'admin : champs _fr / _en
# (django-modeltranslation, voir core/translation.py).
LANGUAGE_CODE = 'fr'
LANGUAGES = [('fr', 'Français'), ('en', 'English')]
LOCALE_PATHS = [BASE_DIR / 'locale']
LANGUAGE_COOKIE_AGE = 365 * 24 * 3600
LANGUAGE_COOKIE_SAMESITE = 'Lax'
MODELTRANSLATION_DEFAULT_LANGUAGE = 'fr'
# Champ anglais vide : la version française s'affiche.
MODELTRANSLATION_FALLBACK_LANGUAGES = ('fr',)
TIME_ZONE = 'Africa/Porto-Novo'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = []  # core/static/ est trouvé automatiquement via AppDirectoriesFinder

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# ── Fichiers envoyés (médias) : Cloudinary ───────────────────────────
# Identifiants lus dans l'environnement (jamais dans le code) : CLOUDINARY_URL
# (cloudinary://<api_key>:<api_secret>@<cloud_name>) ou les 3 variables séparées.
# python-decouple lit aussi .env sans l'exporter dans os.environ : on passe donc les
# identifiants à django-cloudinary-storage par CLOUDINARY_STORAGE.
def _cloudinary_credentials():
    from urllib.parse import unquote, urlsplit
    url = config('CLOUDINARY_URL', default='').strip()
    if url:
        parts = urlsplit(url)
        return {'CLOUD_NAME': parts.hostname or '', 'API_KEY': unquote(parts.username or ''),
                'API_SECRET': unquote(parts.password or '')}
    return {
        'CLOUD_NAME': config('CLOUDINARY_CLOUD_NAME', default=''),
        'API_KEY': config('CLOUDINARY_API_KEY', default=''),
        'API_SECRET': config('CLOUDINARY_API_SECRET', default=''),
    }


CLOUDINARY_STORAGE = _cloudinary_credentials()
USE_CLOUDINARY = all(CLOUDINARY_STORAGE.values())
# En production (DEBUG=False), le disque est en lecture seule (Vercel) : les médias vont
# TOUJOURS sur Cloudinary, jamais sur le disque, même si les identifiants manquent.
# Dans ce cas l'envoi échoue avec une erreur Cloudinary explicite, et
# « manage.py check --deploy » le signale (core.E001).
MEDIA_ON_CLOUDINARY = USE_CLOUDINARY or not DEBUG

STORAGES = {
    # Images (photo, image de partage, projets, captures, avis).
    'default': {
        'BACKEND': ('cloudinary_storage.storage.MediaCloudinaryStorage' if MEDIA_ON_CLOUDINARY
                    else 'django.core.files.storage.FileSystemStorage'),  # dev hors ligne : MEDIA_ROOT
    },
    # Autres fichiers (CV en PDF, SVG, ICO…) : type « raw » chez Cloudinary.
    'raw': {
        'BACKEND': ('core.storage.RawCloudinaryStorage' if MEDIA_ON_CLOUDINARY
                    else 'django.core.files.storage.FileSystemStorage'),
    },
    # Fichiers statiques : déjà rassemblés dans staticfiles/ (versionné) et servis par WhiteNoise.
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
    },
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

RESEND_API_KEY = config('RESEND_API_KEY', default='')

EMAIL_BACKEND = config('EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='noreply@portfolio.com')

CORS_ALLOWED_ORIGINS = config('CORS_ALLOWED_ORIGINS', default='http://localhost:8000', cast=Csv())
CORS_ALLOW_ALL_ORIGINS = DEBUG

CSRF_TRUSTED_ORIGINS = config('CSRF_TRUSTED_ORIGINS', default='http://localhost:8000', cast=Csv())
if SITE_DOMAIN:
    CSRF_TRUSTED_ORIGINS += [SITE_URL, f'https://www.{SITE_DOMAIN}']

REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
    'DEFAULT_THROTTLE_CLASSES': ['rest_framework.throttling.AnonRateThrottle'],
    'DEFAULT_THROTTLE_RATES': {'anon': '10/min'},
}

# ── Jazzmin ──────────────────────────────────────────────────────────
JAZZMIN_SETTINGS = {
    "site_title": "Portfolio Admin",
    "site_header": "Portfolio — Innocent ATCHA",
    "site_brand": "Innocent",
    "site_logo": "img/favicon.svg",
    "login_logo": "img/favicon.svg",
    "site_icon": "img/favicon.svg",
    "site_logo_classes": "",  # carré arrondi, pas de cercle
    "welcome_sign": "Bienvenue dans votre espace d'administration",
    "copyright": "Innocent ATCHA",
    "search_model": ["core.ContactMessage", "core.Project"],
    "topmenu_links": [
        {"name": "Voir le site",  "url": "/",                "new_window": True},
        {"name": "Messages",      "model": "core.ContactMessage"},
        {"name": "Projets",       "model": "core.Project"},
    ],
    "usermenu_links": [
        {"name": "Voir le site", "url": "/", "new_window": True},
    ],
    "show_sidebar": True,
    "navigation_expanded": True,
    "hide_apps": ["auth"],
    "order_with_respect_to": [
        "core",
        "core.SiteConfig",
        "core.Project",
        "core.Skill",
        "core.Service",
        "core.MethodStep",
        "core.Testimonial",
        "core.BudgetRange",
        "core.ContactMessage",
    ],
    "icons": {
        "auth":                  "fas fa-users-cog",
        "auth.user":             "fas fa-user",
        "auth.Group":            "fas fa-users",
        "core":                  "fas fa-layer-group",
        "core.SiteConfig":       "fas fa-sliders-h",
        "core.Skill":            "fas fa-code",
        "core.Project":          "fas fa-rocket",
        "core.Service":          "fas fa-briefcase",
        "core.Testimonial":      "fas fa-star",
        "core.MethodStep":       "fas fa-list-ol",
        "core.BudgetRange":      "fas fa-coins",
        "core.ContactMessage":   "fas fa-envelope",
    },
    "default_icon_parents":  "fas fa-chevron-circle-right",
    "default_icon_children": "fas fa-circle",
    "related_modal_active":  True,
    "custom_css": "admin/css/steep-admin.css",
    "custom_js":  "admin/js/steep-admin.js",
    "use_google_fonts_cdn": False,
    "show_ui_builder": False,
    "changeform_format": "horizontal_tabs",
    "changeform_format_overrides": {
        "core.SiteConfig": "horizontal_tabs",
    },
    "language_chooser": False,
}

JAZZMIN_UI_TWEAKS = {
    "navbar_small_text":          False,
    "footer_small_text":          False,
    "body_small_text":            False,
    "brand_small_text":           False,
    "accent":                     "accent-primary",
    "navbar":                     "navbar-white navbar-light",
    "no_navbar_border":           True,
    "navbar_fixed":               True,
    "layout_boxed":               False,
    "footer_fixed":               False,
    "sidebar_fixed":              True,
    "sidebar":                    "sidebar-light-primary",
    "sidebar_nav_small_text":     False,
    "sidebar_disable_expand":     False,
    "sidebar_nav_child_indent":   True,
    "sidebar_nav_compact_style":  False,
    "sidebar_nav_legacy_style":   False,
    "sidebar_nav_flat_style":     True,
    "theme":                      "default",
    "default_theme_mode":         "light",
    "button_classes": {
        "primary":   "btn-dark",
        "secondary": "btn-outline-dark",
        "info":      "btn-outline-dark",
        "warning":   "btn-outline-warning",
        "danger":    "btn-outline-danger",
        "success":   "btn-dark",
    },
}

# Sécurité renforcée en production
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'

    