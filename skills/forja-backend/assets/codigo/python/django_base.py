"""Piezas para Django 5.2+. Los ajustes van en settings.py; Django ya trae CSRF, sesiones, cabeceras y migraciones."""
import logging
import re
import uuid
from functools import wraps

from django.conf import settings
from django.http import JsonResponse

from limitador import Limitador, Regla, identidad_ip

log = logging.getLogger("app")

# --- settings.py (producción) ---
AJUSTES = dict(
    DEBUG=False,
    SECURE_SSL_REDIRECT=True, SECURE_HSTS_SECONDS=31536000, SECURE_CONTENT_TYPE_NOSNIFF=True,
    SECURE_REFERRER_POLICY="same-origin", X_FRAME_OPTIONS="DENY",
    SESSION_COOKIE_NAME="__Host-sesion", SESSION_COOKIE_SECURE=True, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
    CSRF_COOKIE_NAME="__Host-csrf", CSRF_COOKIE_SECURE=True,
    DATA_UPLOAD_MAX_MEMORY_SIZE=1_048_576,
    PASSWORD_HASHERS=["django.contrib.auth.hashers.Argon2PasswordHasher",
                      "django.contrib.auth.hashers.PBKDF2PasswordHasher"],  # el segundo permite migrar los antiguos
)


def problema(req, estado, titulo, extra=None, cabeceras=None):
    r = JsonResponse({"type": "about:blank", "title": titulo, "status": estado,
                      "request_id": getattr(req, "pedido_id", ""), **(extra or {})},
                     status=estado, content_type="application/problem+json", headers=cabeceras)
    return r


class BordeMiddleware:
    """Primero en MIDDLEWARE: identificador de solicitud y errores uniformes."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, req):
        previo = req.headers.get("X-Request-ID", "")
        req.pedido_id = previo if re.fullmatch(r"[\w-]{8,64}", previo) else str(uuid.uuid4())
        r = self.get_response(req)
        r.headers["X-Request-ID"] = req.pedido_id
        r.headers.setdefault("Cache-Control", "no-store")
        return r


# urls.py raíz: handler400, handler403, handler404 y handler500 apuntan a estas funciones.
def handler400(req, exception=None): return problema(req, 400, "Solicitud no válida")
def handler403(req, exception=None): return problema(req, 403, "Prohibido")
def handler404(req, exception=None): return problema(req, 404, "No encontrado")
def handler500(req): return problema(req, 500, "Error interno")
def csrf_fallo(req, reason=""): return problema(req, 403, "Origen no permitido")  # CSRF_FAILURE_VIEW


_limitador = None


def _obtener():
    global _limitador
    if _limitador is None:
        import valkey
        _limitador = Limitador(valkey.from_url(settings.VALKEY_URL, socket_timeout=0.5, socket_connect_timeout=0.5))
    return _limitador


def ip_cliente(req) -> str:
    """settings.PROXIES = número exacto de proxies propios delante. Con 0 se ignora X-Forwarded-For,
    que cualquiera puede escribir. Gunicorn no corrige REMOTE_ADDR por su cuenta."""
    saltos = getattr(settings, "PROXIES", 0)
    partes = [p.strip() for p in req.META.get("HTTP_X_FORWARDED_FOR", "").split(",") if p.strip()]
    return partes[-saltos] if saltos and len(partes) >= saltos else req.META.get("REMOTE_ADDR", "")


def limitar(regla: Regla, identidad=None):
    def deco(vista):
        @wraps(vista)
        def dentro(req, *a, **k):
            quien = identidad(req) if identidad else identidad_ip(ip_cliente(req))
            r = _obtener().consumir(regla, quien)
            if not r.permitido:
                return problema(req, 429, "Demasiadas solicitudes", cabeceras={"Retry-After": str(max(1, r.espera_s))})
            return vista(req, *a, **k)
        return dentro
    return deco
