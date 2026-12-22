"""Base de FastAPI: errores uniformes, CSRF, tamaño, plazo, límite, salud y cierre ordenado.

Uvicorn confía por defecto en X-Forwarded-For si la conexión viene de 127.0.0.1. Arranca con
`--no-proxy-headers` si no hay proxy, o con `--forwarded-allow-ips=<IP del proxy>` si lo hay.
"""
import asyncio
import logging
import os
import re
import uuid
from contextlib import asynccontextmanager

import valkey.asyncio as valkey
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from limitador import LimitadorAsync, Regla, identidad_ip

log = logging.getLogger("app")
MAX_CUERPO = 1_048_576
PLAZO_S = float(os.environ.get("PLAZO_S", "15"))
SEGUROS = {"GET", "HEAD", "OPTIONS"}
ORIGENES = set(filter(None, os.environ.get("ORIGENES", "").split(",")))
CABECERAS = {
    "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    "Strict-Transport-Security": "max-age=31536000",
}


def problema(estado: int, titulo: str, pedido_id: str = "", extra: dict | None = None, cabeceras: dict | None = None):
    cuerpo = {"type": "about:blank", "title": titulo, "status": estado, "request_id": pedido_id, **(extra or {})}
    return JSONResponse(cuerpo, estado, media_type="application/problem+json", headers=cabeceras)


class Borde:
    """Middleware ASGI puro: BaseHTTPMiddleware complica el streaming y la cancelación."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        cab = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        previo = cab.get("x-request-id", "")
        pid = previo if re.fullmatch(r"[\w-]{8,64}", previo) else str(uuid.uuid4())
        scope.setdefault("state", {})["pedido_id"] = pid
        inicio = False

        async def enviar(m):
            nonlocal inicio
            if m["type"] == "http.response.start":
                inicio = True
                ya = {k.lower() for k, _ in m["headers"]}
                m["headers"] = [*m["headers"], (b"x-request-id", pid.encode()),
                                *((k.lower().encode(), v.encode()) for k, v in CABECERAS.items() if k.lower().encode() not in ya)]
            await send(m)

        async def rechazar(estado, titulo, **kw):
            await problema(estado, titulo, pid, **kw)(scope, receive, enviar)

        # CSRF: el navegador declara de dónde viene. Sin cabeceras, no es un navegador moderno.
        if scope["method"] not in SEGUROS:
            sitio, origen = cab.get("sec-fetch-site"), cab.get("origin")
            propio = origen is not None and origen.split("://", 1)[-1] == cab.get("host")
            if not (origen in ORIGENES or sitio in ("same-origin", "none") or (sitio is None and (origen is None or propio))):
                return await rechazar(403, "Origen no permitido")

        largo = cab.get("content-length", "")
        if largo.isdigit() and int(largo) > MAX_CUERPO:
            return await rechazar(413, "Cuerpo demasiado grande")
        leido = 0

        async def recibir():
            nonlocal leido
            m = await receive()
            leido += len(m.get("body", b""))
            if leido > MAX_CUERPO:  # cubre los envíos por partes, sin Content-Length
                raise HTTPException(413, "Cuerpo demasiado grande")
            return m

        try:
            async with asyncio.timeout(PLAZO_S):  # cancela async def; no detiene hilos ni la consulta en la base
                await self.app(scope, recibir, enviar)
        except TimeoutError:
            log.warning("plazo agotado", extra={"pedido_id": pid})
            if not inicio:
                await rechazar(503, "La operación tardó demasiado", cabeceras={"Retry-After": "5"})


@asynccontextmanager
async def vida(app: FastAPI):
    app.state.cache = valkey.from_url(os.environ["VALKEY_URL"], socket_timeout=0.5, socket_connect_timeout=0.5)
    app.state.limitador = LimitadorAsync(app.state.cache)
    yield
    await app.state.cache.aclose()


app = FastAPI(lifespan=vida, openapi_url="/openapi.json" if os.environ.get("ENTORNO") == "local" else None)
app.add_middleware(Borde)


@app.exception_handler(StarletteHTTPException)
async def _http(req: Request, e: StarletteHTTPException):
    return problema(e.status_code, str(e.detail), req.state.pedido_id, cabeceras=e.headers)


@app.exception_handler(RequestValidationError)
async def _validacion(req: Request, e: RequestValidationError):
    # Sin `input`: devolvería la contraseña o el dato que se rechazó.
    errores = [{"campo": ".".join(map(str, x["loc"][1:])), "mensaje": x["msg"]} for x in e.errors()]
    return problema(422, "Datos no válidos", req.state.pedido_id, {"errors": errores})


@app.exception_handler(Exception)
async def _inesperado(req: Request, e: Exception):
    log.exception("error no controlado", extra={"pedido_id": req.state.pedido_id})
    return problema(500, "Error interno", req.state.pedido_id)


def limitar(regla: Regla, identidad=None):
    """Dependencia: `dependencies=[Depends(limitar(REGLA))]`. Con sesión, pasa el usuario como identidad."""
    async def dep(req: Request):
        quien = identidad(req) if identidad else identidad_ip(req.client.host if req.client else "")
        r = await req.app.state.limitador.consumir(regla, quien)
        if not r.permitido:
            raise HTTPException(429, "Demasiadas solicitudes", headers={"Retry-After": str(max(1, r.espera_s))})
    return dep


@app.get("/salud/viva")
async def viva():
    return {"estado": "ok"}


@app.get("/salud/lista")
async def lista(req: Request):
    try:
        await req.app.state.cache.ping()  # agrega aquí la base de datos
    except Exception:
        raise HTTPException(503, "No disponible") from None
    return {"estado": "ok"}
