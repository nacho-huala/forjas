# FastAPI

Pieza base: `assets/codigo/python/fastapi_base.py`, probada con FastAPI 0.168. Sigue en 0.x: fija la versión y lee las notas al actualizar. Referencia de la comunidad: github.com/zhanymkanov/fastapi-best-practices.

## Estructura
```
src/
├── pedidos/   router.py · schemas.py · service.py · models.py · dependencies.py · exceptions.py
├── config.py  · db.py · borde.py · main.py
migraciones/   · tests/
```

## Lo esencial
- `async def` solo si **todo** lo que llama es asíncrono. Si no, `def`: FastAPI lo corre en un hilo. El grupo de hilos es limitado (40 por defecto) y lo comparten dependencias y rutas.
- Dependencias para sesión, usuario y permisos. Se calculan una vez por solicitud. Prefiérelas `async` si son triviales.
- `lifespan` para crear y cerrar pools; no `on_event`.
- `response_model` o anotación de retorno en todas las rutas: es el filtro de salida.
- Documentación desactivada fuera de local, salvo API pública.
- Middleware ASGI puro, no `BaseHTTPMiddleware`, si hay streaming o cancelación.
- El manejador por defecto de errores de validación **devuelve el valor recibido**, incluida una contraseña. La pieza base lo quita.

## Base de datos
```python
import os
from collections.abc import AsyncIterator
from typing import Annotated
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

motor = create_async_engine(
    os.environ["DATABASE_URL"],  # postgresql+psycopg://…
    pool_size=5, max_overflow=5, pool_timeout=2, pool_pre_ping=True, pool_recycle=1800,
    connect_args={"options": "-c statement_timeout=5000 -c idle_in_transaction_session_timeout=10000"})
Sesiones = async_sessionmaker(motor, expire_on_commit=False)

async def sesion() -> AsyncIterator[AsyncSession]:
    async with Sesiones() as s:
        yield s  # sin commit: lo decide el servicio, con `async with s.begin()`

Db = Annotated[AsyncSession, Depends(sesion)]
```
`expire_on_commit=False` porque recargar atributos tras confirmar falla en `async`. El código de una dependencia posterior a `yield` puede ejecutarse **después** de enviar la respuesta: confirma antes, en el servicio, para no responder 201 y luego fallar.

## Acceso denegado por defecto
```python
from fastapi import FastAPI, HTTPException, Request
from fastapi.routing import APIRoute

def publico() -> None:
    """Marca una ruta como pública de forma explícita."""

def exige(permiso: str):
    async def dep(req: Request):
        usuario = getattr(req.state, "usuario", None)  # lo carga la dependencia de sesión
        if usuario is None:
            raise HTTPException(401, "Inicia sesión")
        if permiso not in usuario.permisos:
            raise HTTPException(403, "Sin permiso")
        return usuario
    dep.acceso = permiso
    return dep

def rutas_sin_acceso(app: FastAPI) -> list[str]:
    def declara(d) -> bool:
        return d.call is publico or hasattr(d.call, "acceso") or any(map(declara, d.dependencies))
    return [f"{sorted(r.methods)} {r.path}" for r in app.routes if isinstance(r, APIRoute) and not declara(r.dependant)]

# En las pruebas:  assert rutas_sin_acceso(app) == []
```
Úsalo así: `usuario: Annotated[Usuario, Depends(exige("pedidos:leer"))]`. Falta el nivel de objeto: el servicio filtra por organización en la consulta.

## Otros
- **Refresco** con la pieza base: `await s.run_sync(lambda x: rotar(x.connection(), token))`, confirmando también ante `TokenReutilizado`.
- **Argon2:** `await asyncio.to_thread(hasher.verify, …)`, con un semáforo que limite cuántos corren a la vez.
- **HTTP saliente:** un `httpx2.AsyncClient(timeout=httpx2.Timeout(5, connect=2))` creado en `lifespan`.
- **SSE:** `StreamingResponse` con plazo de inactividad. Excluye esas rutas del plazo total.
- **Pruebas:** `httpx2.ASGITransport`, y `dependency_overrides` solo para terceros.
- **ORJSONResponse:** mide antes. Con `response_model`, Pydantic ya serializa rápido.

## Al auditar
- [ ] Bloqueos dentro de `async def`
- [ ] `BackgroundTasks` con trabajo que no puede perderse
- [ ] Sesión de la solicitud usada en una tarea posterior
- [ ] Rutas sin `response_model`; esquemas que heredan del modelo de base
- [ ] `/docs` público; `allow_origins=["*"]`
- [ ] `--forwarded-allow-ips='*'`
