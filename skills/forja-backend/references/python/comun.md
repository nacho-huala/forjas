# Python: común a los tres frameworks

**Versiones (2026-12-22):** Python 3.13 o 3.14 para empezar. Comprueba en PyPI fecha y versión antes de agregar algo: varias librerías conocidas están detenidas.

| Para | Usar | Evitar |
|---|---|---|
| Proyecto y bloqueo | `uv` con `uv.lock` | `requirements.txt` sin versiones |
| Linter y formato | `ruff` | — |
| Tipos | `mypy` o `pyright` en modo estricto, al menos en servicios | — |
| Contraseñas | `argon2-cffi`, `pwdlib` | `passlib` 1.7.4, detenida desde 2020 (la 1.9 la publica otro equipo: evalúala) |
| JWT | `pyjwt[crypto]`, `joserfc` | Decodificar sin `algorithms` |
| OAuth y OIDC | `authlib`; en Django, `django-allauth` | Implementarlo a mano |
| HTTP saliente | `httpx2` (continuación de `httpx` a cargo de Pydantic; el cliente de pruebas de Starlette ya lo pide), con cliente reutilizado y plazo explícito | `requests` sin `timeout` |
| Reintentos | `tenacity` | Bucles propios |
| Tareas | Celery, Dramatiq, Taskiq, Procrastinate | `arq`, en mantenimiento |
| Valkey o Redis | `valkey` o `redis` | `aioredis` |
| Pruebas | `pytest`, `testcontainers`, `factory-boy` | Simular la base |

## Síncrono o asíncrono
- `async` ayuda a **esperar** muchas cosas a la vez. No acelera el cálculo ni una consulta.
- Una sola llamada bloqueante dentro de `async def` detiene **todas** las solicitudes de ese proceso: `requests`, `time.sleep`, un driver síncrono, Argon2, leer un archivo grande. Muévela a un hilo (`asyncio.to_thread`) o usa la versión asíncrona.
- Cálculo pesado: otro proceso o una cola. Los hilos no lo aceleran en el intérprete habitual.
- No mezcles por moda: Flask o Django síncronos con varios procesos sirven muy bien a la mayoría.
- En `async`, no compartas una sesión de base entre tareas concurrentes; una por tarea. Usa `TaskGroup`, y guarda referencia a toda tarea que lances.

## SQLAlchemy 2
- Estilo 2.0: `Mapped`, `mapped_column`, `select()`. No `session.query`.
- Desde la 2.1, para `async` instala `sqlalchemy[asyncio]`: `greenlet` ya no viene incluido.
- `lazy="raise"` en las relaciones convierte un N+1 silencioso en un error visible. Carga explícita: `selectinload` para listas, `joinedload` para uno.
- Convención de nombres en `MetaData`, para que Alembic pueda modificar restricciones.
- Inserción masiva: `session.execute(insert(Modelo), lista)`.
- `text()` siempre con parámetros `:nombre`. Nombres de columna, desde un diccionario fijo.

```python
from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    metadata = MetaData(naming_convention={
        "ix": "ix_%(column_0_label)s", "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s", "pk": "pk_%(table_name)s"})
```

## Alembic
`alembic revision --autogenerate`, **leer** el resultado, probar subida y bajada. `alembic check` en CI detecta modelos sin migrar. Una sola cabeza: `alembic heads`. La URL sale del entorno, no de `alembic.ini`.

## Servidor
- Procesos según CPU y memoria; en Kubernetes suele convenir uno por contenedor y más réplicas.
- **IP real:** Uvicorn confía por defecto en `X-Forwarded-For` si la conexión viene de `127.0.0.1`. Usa `--forwarded-allow-ips` con la IP exacta del proxy, o `--no-proxy-headers` si no hay. Gunicorn con trabajadores propios **no** corrige `REMOTE_ADDR`.
- `--max-requests` con variación mitiga fugas de memoria mientras las buscas.
- Nunca el servidor de desarrollo en producción.
