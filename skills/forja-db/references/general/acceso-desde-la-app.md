# Lo que la app le hace a la base

Vale para cualquier lenguaje u ORM. Aquí se mira el efecto en la base; el resto del backend queda fuera.

## Conexiones
- Un **pool por proceso**, creado una vez. Cuenta el total: instancias × procesos × (tamaño + excedente), más tareas y administración, por debajo del máximo del servidor.
- Más conexiones no es más velocidad. Pasado cierto punto compiten por CPU y disco. Parte con pocas (del orden de los núcleos por dos a cuatro, para toda la app) y sube con mediciones.
- Con funciones *serverless* o muchos procesos, usa un pooler externo. En modo transacción no conserva estado de sesión: variables, bloqueos consultivos o tablas temporales.
- Configura espera máxima, vida máxima menor que la del firewall, y validación de conexiones muertas.
- Cada petición devuelve su conexión, también si falla. Una tarea en segundo plano abre la suya: no hereda la de la petición.

## N+1
Una consulta por la lista y otra por cada elemento. Se detecta contando consultas por petición. Se corrige trayendo la relación en la misma operación:

| | Conviene | Cuidado |
|---|---|---|
| `JOIN` | Relación a uno | Con varias listas multiplica filas |
| Segunda consulta con `IN` | Relación a muchos | Listas enormes: por bloques |

Desactivar la carga diferida, o hacer que falle en pruebas, evita que vuelva.

## Lecturas
- Trae solo las columnas y filas que usas. En volúmenes grandes, evita construir objetos completos del ORM: proyecta.
- Límite máximo en toda lista que un cliente pueda pedir.
- Exportaciones grandes con cursor del lado del servidor.

## Escrituras
- Muchas filas: inserción múltiple o carga masiva, no un bucle con un viaje por fila.
- *Upsert* con la sentencia del motor, no "buscar y luego insertar".
- Una transacción por operación de negocio, abierta por quien la conoce, no por cada función auxiliar.
- Reintenta solo errores transitorios (deadlock, serialización, conexión) y solo si la operación es idempotente. Una clave de idempotencia evita cobros dobles.

## Caché
Cuando la consulta ya es buena y se repite más de lo que cambia. Define **quién invalida**, cuánto puede estar viejo y qué pasa si la caché cae o expira para todos a la vez. No escondas con caché una consulta a la que le falta un índice. No mezcles datos de clientes en una misma clave.

## Pruebas
Contra el mismo motor y versión que producción, por ejemplo en un contenedor. Otro motor oculta diferencias de tipos, bloqueos y SQL.

## Señales por ecosistema
| | Revisar |
|---|---|
| SQLAlchemy | `selectinload`/`joinedload`; `pool_pre_ping`; `expire_on_commit=False` en sesiones async, donde recargar atributos tras el commit falla; `insert()` con lista de filas |
| Alembic | `autogenerate` se revisa a mano; `autocommit_block()` para índices concurrentes |
| Django | `select_related`/`prefetch_related`; `CONN_MAX_AGE`; `AddIndexConcurrently` |
| EF Core | `Include` con `AsSplitQuery`; `AsNoTracking`; parámetros `nvarchar` contra columnas `varchar` |
| Prisma, Drizzle, TypeORM | Tamaño de pool por instancia; SQL generado; `synchronize` apagado en producción |
| Hibernate | `JOIN FETCH`; *batch size*; sesión abierta en la vista |

Confirma nombres y opciones en la versión instalada.
