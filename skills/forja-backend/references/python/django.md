# Django

**Versiones (2026-12-22):** 5.2 LTS, con seguridad hasta abril de 2028, para máxima estabilidad; 6.1 es la actual y exige Python 3.12 o superior. Piezas: `assets/codigo/python/django_base.py`, probadas con 6.1.

Lo que ya trae y no hay que reemplazar: ORM, **migraciones propias (no Alembic)**, sesiones en servidor, CSRF, permisos, contraseñas, administración, y desde la 6.0 CSP y la interfaz de tareas.

## Empezar bien
- **Modelo de usuario propio** desde la primera migración: cambiarlo después es doloroso.
- Aplicaciones por dominio. Lógica en `services.py` (escrituras) y `selectors.py` (lecturas); vistas delgadas.
- Configuración desde el entorno, sin valores de respaldo para `SECRET_KEY`. `python manage.py check --deploy` en CI.
- Señales solo para desacoplar aplicaciones reutilizables. No para reglas de negocio: son invisibles y no se ejecutan en operaciones masivas.

## Acceso denegado por defecto
Django 5.1 o superior incluye el middleware:
```python
MIDDLEWARE += ["django.contrib.auth.middleware.LoginRequiredMiddleware"]  # tras AuthenticationMiddleware
# Excepciones explícitas con @login_not_required
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.DjangoModelPermissions"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.CursorPagination", "PAGE_SIZE": 50,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
}
```
`DjangoModelPermissions` **no exige permiso para leer**: solo autenticación. Para exigir `view_`, define una subclase con `perms_map["GET"]`. `CursorPagination` necesita `ordering`; por defecto busca un campo `created`.

**Permiso por objeto:** filtra en `get_queryset`, no en la vista:
```python
class PedidoViewSet(viewsets.ModelViewSet):
    def get_queryset(self):
        return Pedido.objects.filter(organizacion__membresias__usuario=self.request.user)
```
Revisa además los **campos relacionados** de los serializadores: `PrimaryKeyRelatedField(queryset=Cliente.objects.all())` acepta el cliente de otro.

## API
- **DRF** o **Django Ninja** (tipado, con Pydantic). `drf-spectacular` para OpenAPI.
- Lista explícita en `fields`; nunca `"__all__"`. `read_only_fields` para lo que decide el servidor.
- Serializadores distintos para entrada y salida.
- Web propia: **sesión de Django con CSRF**, no JWT. Si necesitas tokens, `djangorestframework-simplejwt` con vida corta, `ROTATE_REFRESH_TOKENS`, `BLACKLIST_AFTER_ROTATION` y clave distinta de `SECRET_KEY`.

## ORM
- `select_related` para uno, `prefetch_related` para muchos. `assertNumQueries` en pruebas.
- `F()` para sumas atómicas, `select_for_update()` dentro de `atomic()`. `ATOMIC_REQUESTS` alarga transacciones: mejor explícitas.
- Reglas en `Meta.constraints`; la validación del formulario no protege la base.
- `iterator()` en recorridos grandes; `bulk_create` y `update()` no llaman a `save()` ni a las señales.
- `.raw()`, `.extra()` y `RawSQL` con parámetros.
- Pool y plazos en PostgreSQL:
```python
DATABASES["default"]["CONN_MAX_AGE"] = 0  # incompatible con el pool
DATABASES["default"]["OPTIONS"] = {"pool": {"min_size": 1, "max_size": 5, "timeout": 2}, "options": "-c statement_timeout=5000"}
```

## Migraciones
`makemigrations --check` en CI. `sqlmigrate` antes de aprobar. Índices grandes con `AddIndexConcurrently` y `atomic = False`. Quitar un campo en dos despliegues. `RunPython` por lotes, con reversa, y con `apps.get_model`, no importando el modelo.

## Tareas
- **Celery** sigue siendo lo completo. Encola con `transaction.on_commit(lambda: tarea.delay(pedido.id))`: si no, el trabajador puede buscar una fila que aún no existe. En pruebas, `TestCase` no confirma: usa `captureOnCommitCallbacks`.
- `django.tasks` (6.0) define y encola, pero **los trabajadores los pone un backend externo**, por ejemplo `django-tasks-db`. Los incluidos son para desarrollo y pruebas.

## Asíncrono
Las vistas `async` sirven para esperar terceros o streaming. El ORM tiene métodos `a…` (`aget`, `acreate`, `async for`), que por dentro usan hilos; `atomic()` no funciona en `async`: agrupa la transacción en una función con `sync_to_async`. Si hay middleware síncrono, se pierde parte del beneficio.

## Seguridad
- Ajustes en `django_base.py`. `ALLOWED_HOSTS` exacto: `*` permite falsificar enlaces de recuperación.
- `SECURE_PROXY_SSL_HEADER` solo si **tu** proxy borra y vuelve a poner esa cabecera.
- `__Host-` en desarrollo sin HTTPS no funciona: esos ajustes, solo en producción.
- `mark_safe` y `|safe`, con nada que venga del usuario. Para HTML permitido, `nh3`; `bleach` está en retiro.
- **Administración:** ruta propia, segundo factor, red restringida y permisos mínimos. No es el panel de tus clientes.
- Fuerza bruta: `django-axes`, o la pieza de límites sobre el login.
- `django-allauth` para OAuth, OIDC, segundo factor y passkeys; revisa su vinculación automática por correo.

## Al auditar
- [ ] `DEBUG`, `ALLOWED_HOSTS`, `check --deploy`
- [ ] `get_queryset` sin filtrar por organización
- [ ] `fields = "__all__"`; relaciones sin acotar
- [ ] `csrf_exempt` con autenticación por sesión
- [ ] `.delay()` dentro de una transacción
- [ ] Señales con reglas de negocio
- [ ] Listas sin paginar; N+1 en serializadores y administración
