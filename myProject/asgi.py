"""ASGI : /mcp vers le serveur MCP, tout le reste vers Django."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myProject.settings')
django_app = get_asgi_application()

from django.conf import settings  # noqa: E402
from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler  # noqa: E402

if settings.DEBUG:  # comme runserver : fichiers statiques en développement
    django_app = ASGIStaticFilesHandler(django_app)

from myProject.mcp import mcp  # noqa: E402  (Django doit être prêt)

mcp_app = mcp.streamable_http_app()
MCP_PREFIXES = ("/mcp", "/.well-known/oauth-protected-resource")


async def application(scope, receive, send):
    if scope["type"] == "lifespan" or scope.get("path", "").startswith(MCP_PREFIXES):
        await mcp_app(scope, receive, send)
    else:
        await django_app(scope, receive, send)
