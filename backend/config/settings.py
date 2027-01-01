import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

ON_VERCEL = bool(os.environ.get("VERCEL"))

# Local settings; real environment variables win. Never read on the live site.
if not ON_VERCEL and (BASE_DIR / ".env").exists():
    for line in (BASE_DIR / ".env").read_text().splitlines():
        key, separator, value = line.partition("=")
        if separator and not key.lstrip().startswith("#"):
            os.environ.setdefault(key.strip(), value.strip())

DEBUG = not ON_VERCEL and os.environ.get("DEBUG") == "1"

SECRET_KEY = os.environ.get("SECRET_KEY") or ("local-development-only" if DEBUG else "")
if not SECRET_KEY:
    raise ImproperlyConfigured("Set SECRET_KEY.")

if not os.environ.get("DATABASE_URL"):
    raise ImproperlyConfigured("Set DATABASE_URL to a Postgres database.")
DATABASES = {"default": dj_database_url.config(conn_max_age=0)}

if DEBUG:
    ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver", "back"]  # "back" is the API in compose.yaml.
    # The Next.js dev server proxies /api here, so the browser's origin differs.
    CSRF_TRUSTED_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:3100"]
else:
    hosts = [os.environ.get(name) for name in ("VERCEL_PROJECT_PRODUCTION_URL", "VERCEL_BRANCH_URL", "VERCEL_URL")]
    hosts += os.environ.get("ALLOWED_HOSTS", "").split(",")
    ALLOWED_HOSTS = [host.strip() for host in hosts if host and host.strip()]
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

# The address people and agents use, whichever server answers.
SITE_URL = os.environ.get("SITE_URL", "").rstrip("/")
if not SITE_URL:
    SITE_URL = f"https://{os.environ.get('VERCEL_PROJECT_PRODUCTION_URL', '')}" if ON_VERCEL else "http://localhost:3000"
MCP_URL = f"{SITE_URL}/api/mcp/"

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.postgres",
    "oauth2_provider",
    "planner",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{name}"}
    for name in ("MinimumLengthValidator", "CommonPasswordValidator", "NumericPasswordValidator")
]

SESSION_COOKIE_AGE = 60 * 60 * 24 * 30

# Plans are wall-clock times: 09:00 stays 09:00 wherever you open the app.
USE_TZ = False
TIME_ZONE = "UTC"

# Agents send pictures as text inside a request. Vercel accepts up to 4.5 MB.
DATA_UPLOAD_MAX_MEMORY_SIZE = 4_500_000

# Logging in AI agents. Their permissions are the scopes.
OAUTH2_PROVIDER_APPLICATION_MODEL = "oauth2_provider.Application"
OAUTH2_PROVIDER = {
    "SCOPES": dict.fromkeys(["read", "private", "write", "delete", "account"], ""),
    # Follow today's security advice for OAuth (RFC 9700): the code flow with PKCE only, and only hashes of tokens stored.
    **{f"COMPLIANT_BCP_RFC9700_{rule}": True for rule in (
        "IMPLICIT_GRANT", "PASSWORD_GRANT", "PKCE_METHOD", "PKCE_REQUIRED", "ACCESS_TOKEN_TRANSPORT", "AUTHZ_RESPONSE_ISS",
        "TOKEN_STORAGE", "REFRESH_TOKEN", "REDIRECT_URI_MATCHING")},
    "REFRESH_TOKEN_REUSE_PROTECTION": True,
    "ACCESS_TOKEN_EXPIRE_SECONDS": 60 * 60,
    "REFRESH_TOKEN_EXPIRE_SECONDS": 60 * 60 * 24 * 90,
    "AUTHORIZATION_CODE_EXPIRE_SECONDS": 60,
    "ALLOW_LOCALHOST_LOOPBACK": True,  # Claude Code returns to http://localhost on any free port.
    "CIMD_ENABLED": True,  # Agents may introduce themselves with the address of a page about them.
    "CIMD_METADATA_FETCHER": "planner.api.oauth.ClientDocumentFetcher",
    "OIDC_ISS_ENDPOINT": SITE_URL,
}
