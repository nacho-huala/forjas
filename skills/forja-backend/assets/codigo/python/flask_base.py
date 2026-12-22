"""Base de Flask: errores uniformes, CSRF, tamaño, límite, salud. El plazo lo ponen Gunicorn, la base y los clientes HTTP."""
import logging
import os
import re
import uuid
from functools import wraps

import valkey
from flask import Flask, g, jsonify, request
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from limitador import Limitador, Regla, identidad_ip

log = logging.getLogger("app")
ORIGENES = set(filter(None, os.environ.get("ORIGENES", "").split(",")))


def problema(estado, titulo, extra=None, cabeceras=None):
    r = jsonify({"type": "about:blank", "title": titulo, "status": estado, "request_id": g.get("pedido_id", ""), **(extra or {})})
    r.status_code, r.mimetype = estado, "application/problem+json"
    r.headers.update(cabeceras or {})
    return r


def crear_app(**config):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ["SECRET_KEY"], MAX_CONTENT_LENGTH=1_048_576,
        SESSION_COOKIE_NAME="__Host-sesion", SESSION_COOKIE_SECURE=True, SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_PATH="/", **config)
    # Solo si hay exactamente ese número de proxies propios delante. Sin proxy, 0.
    saltos = int(os.environ.get("PROXIES", "0"))
    if saltos:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=saltos, x_proto=saltos, x_host=0)
    cache = valkey.from_url(os.environ["VALKEY_URL"], socket_timeout=0.5, socket_connect_timeout=0.5)
    app.extensions["limitador"] = Limitador(cache)

    @app.before_request
    def borde():
        previo = request.headers.get("X-Request-ID", "")
        g.pedido_id = previo if re.fullmatch(r"[\w-]{8,64}", previo) else str(uuid.uuid4())
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return None
        sitio, origen = request.headers.get("Sec-Fetch-Site"), request.headers.get("Origin")
        propio = origen is not None and origen.split("://", 1)[-1] == request.host
        if origen in ORIGENES or sitio in ("same-origin", "none") or (sitio is None and (origen is None or propio)):
            return None
        return problema(403, "Origen no permitido")

    @app.after_request
    def cabeceras(r):
        r.headers["X-Request-ID"] = g.get("pedido_id", "")
        for k, v in {"X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store",
                     "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
                     "Strict-Transport-Security": "max-age=31536000"}.items():
            r.headers.setdefault(k, v)
        return r

    @app.errorhandler(HTTPException)
    def _http(e):
        return problema(e.code or 500, e.name)

    @app.errorhandler(RecursionError)  # JSON con miles de niveles
    def _anidado(e):
        return problema(400, "Solicitud no válida")

    @app.errorhandler(Exception)
    def _inesperado(e):
        log.exception("error no controlado", extra={"pedido_id": g.get("pedido_id", "")})
        return problema(500, "Error interno")

    @app.get("/salud/viva")
    def viva():
        return {"estado": "ok"}

    @app.get("/salud/lista")
    def lista():
        try:
            cache.ping()  # agrega aquí la base de datos
        except Exception:
            return problema(503, "No disponible")
        return {"estado": "ok"}

    return app


def limitar(regla: Regla, identidad=None):
    def deco(f):
        @wraps(f)
        def dentro(*a, **k):
            from flask import current_app
            quien = identidad() if identidad else identidad_ip(request.remote_addr or "")
            r = current_app.extensions["limitador"].consumir(regla, quien)
            if not r.permitido:
                return problema(429, "Demasiadas solicitudes", cabeceras={"Retry-After": str(max(1, r.espera_s))})
            return f(*a, **k)
        return dentro
    return deco
