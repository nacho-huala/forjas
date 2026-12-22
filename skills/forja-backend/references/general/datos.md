# Datos desde el backend

El diseño de tablas, índices y operación corresponde a `forja-db`. Aquí, cómo usarlos bien.

## ORM o SQL
**ORM por defecto**, para escrituras y lecturas comunes. **SQL propio, siempre parametrizado**, cuando la consulta es de informes, usa funciones del motor o el ORM genera algo peor. Ambos conviven: no fuerces una consulta de ventanas en el ORM, ni escribas a mano cada `INSERT`.

Mira el SQL generado en desarrollo. Una consulta que nadie leyó es la que falla con volumen.

## Consultas
- **N+1:** carga la relación junto con la lista. Una prueba que cuente consultas por endpoint evita que vuelva.
- Solo las columnas necesarias en listas y exportaciones.
- Límite siempre. Cursor en listas largas.
- Agrega en la base, no en memoria.
- Exportaciones grandes con cursor del servidor y respuesta en streaming, o en una cola.

## Transacciones
- La abre el servicio, por operación de negocio. Cortas, sin llamadas externas dentro.
- Evita leer, calcular y escribir: `UPDATE … SET saldo = saldo - :x WHERE id = :id AND saldo >= :x` y comprobar filas afectadas; o versión optimista; o `FOR UPDATE`.
- Conflicto de serialización o deadlock: repetir la transacción **completa**, pocas veces.
- Violación de unicidad: es un resultado esperado, conviértela en 409.

## Conexiones
Un pool por proceso, creado al arrancar. `instancias × procesos × (pool + excedente)` más los trabajadores debe quedar bajo el máximo del servidor. Pool de 5–10 por proceso para empezar. Espera de 2 s y `statement_timeout` en la conexión. En *serverless*, pooler externo.

## Migraciones
| | Herramienta | Cuidado |
|---|---|---|
| SQLAlchemy | Alembic | Revisa el autogenerado: confunde renombrar con borrar y crear |
| Django | `makemigrations` / `migrate` | `sqlmigrate` para ver el SQL; `makemigrations --check` en CI |
| Drizzle | `drizzle-kit generate` / `migrate` | `push` solo en prototipos |
| Prisma 7 | `prisma migrate dev` / `deploy` | Ver la nota de versiones en `javascript/comun.md` |
| TypeORM | `migration:generate` / `run` | `synchronize: false` siempre |

- Paso propio del despliegue, **una sola vez**, con un rol distinto al de la app. No al arrancar cada proceso.
- La versión anterior sigue viva durante el despliegue: expandir, migrar datos, contraer.
- Relleno masivo por lotes, fuera de la migración de esquema.
- CI aplica todas desde cero y compara con los modelos.

## Pruebas
Contra el mismo motor que producción, en contenedor. Cada prueba en una transacción que se revierte, o base por proceso.
