# Flask

Pieza base: `assets/codigo/python/flask_base.py`, probada con Flask 3.1. Flask trae poco a propósito: lo que Django incluye, aquí se decide y se mantiene.

## Lo esencial
- **Fábrica** `crear_app()` y *blueprints* por dominio. Extensiones con `init_app`.
- `current_app` y `g` existen solo dentro de una solicitud; en un hilo o tarea se abre `app.app_context()`.
- Síncrono: varios procesos con hilos (`gunicorn -w 4 --threads 8`). `async def` funciona, pero ocupa un trabajador igual; si todo es asíncrono, usa FastAPI o Quart.
- `flask run` y `debug=True` nunca en producción: el depurador permite ejecutar código.

## Validación
Flask no valida. Pydantic en el borde:
```python
from functools import wraps
from flask import request
from pydantic import BaseModel, ValidationError
from flask_base import problema

def valida(esquema: type[BaseModel]):
    def deco(f):
        @wraps(f)
        def dentro(*a, **k):
            try:
                datos = esquema.model_validate_json(request.get_data())
            except ValidationError as e:
                errores = [{"campo": ".".join(map(str, x["loc"])), "mensaje": x["msg"]} for x in e.errors(include_input=False, include_url=False)]
                return problema(422, "Datos no válidos", {"errors": errores})
            return f(datos, *a, **k)
        return dentro
    return deco
```
Con `ConfigDict(extra="forbid")` en cada esquema. Si quieres OpenAPI, APIFlask o flask-smorest.

## Acceso denegado por defecto
```python
from flask import current_app, g, request
from flask_base import problema

def acceso(permiso: str | None):
    """@acceso("pedidos:leer") o @acceso(None) para declarar la ruta pública."""
    def deco(f):
        f.acceso = permiso
        return f
    return deco

def revisar_acceso():  # app.before_request(revisar_acceso)
    vista = current_app.view_functions.get(request.endpoint or "")
    if vista is None or request.path.startswith("/salud/"):
        return None
    if not hasattr(vista, "acceso"):
        current_app.logger.error("ruta sin acceso declarado: %s", request.endpoint)
        return problema(403, "Prohibido")
    if vista.acceso is None:
        return None
    if g.get("usuario") is None:
        return problema(401, "Inicia sesión")
    return None if vista.acceso in g.usuario.permisos else problema(403, "Sin permiso")
```
`@acceso` va justo debajo de `@app.get(…)`, por encima de los demás decoradores.

## Base de datos y migraciones
SQLAlchemy 2 directo, o Flask-SQLAlchemy. **Alembic**, solo o mediante Flask-Migrate, que es una envoltura del mismo. Motor con plazo por sentencia, como en la guía de FastAPI. Sesión por solicitud: se abre al usarla y se **cierra siempre** en `teardown_request`.

## Sesión y CSRF
- La sesión por defecto va **firmada, no cifrada, dentro de la cookie**: el usuario la lee y no se puede revocar. Guarda ahí solo un identificador opaco, y el resto en el servidor (`esquema.sql`, o Flask-Session).
- La pieza base comprueba el origen. Con formularios HTML, Flask-WTF.
- `SECRET_KEY` larga y del entorno; `SECRET_KEY_FALLBACKS` permite rotarla.
- Flask-Login no publica versiones desde 2023: funciona, pero es poca lógica y puedes asumirla.

## Plazos
No hay cancelación por solicitud. Se combinan `statement_timeout`, plazos de los clientes HTTP y `--timeout` de Gunicorn como último recurso (exacto solo con trabajadores `sync`).

## Al auditar
- [ ] `debug=True`; consola de Werkzeug accesible
- [ ] `SECRET_KEY` fija o por defecto; datos sensibles en `session`
- [ ] `request.get_json()` directo al modelo
- [ ] `render_template_string` o `|safe` con texto del usuario
- [ ] `ProxyFix` ausente tras un proxy, o presente sin proxy
- [ ] Sesiones de base sin cerrar ante errores
