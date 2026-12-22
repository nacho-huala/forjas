# PostgreSQL

**Versiones (2026-12-22):** con soporte 15 a 19. La 14 ya terminó; la 15 termina en noviembre de 2027. Para empezar: 18, o 19 si tus extensiones y proveedor ya la admiten. Confirma en postgresql.org/support/versioning.

Referencias para profundizar, si el usuario las tiene o quiere instalarlas: `supabase-postgres-best-practices` (github.com/supabase/agent-skills, MIT) y `pg-aiguide` de Tiger Data (Apache-2.0).

## Tipos y claves
- `bigint GENERATED ALWAYS AS IDENTITY`, no `serial`. UUID: `uuidv7()` nativo desde la 18; antes, generarlo en la app o con extensión.
- `timestamptz` siempre. No guarda la zona: guarda el instante. Si la zona importa, otra columna.
- `text` con `CHECK (length(x) <= n)`; `varchar(n)` rinde igual. `numeric(p,s)` para dinero, no `money`.
- `jsonb`, no `json`. Índice GIN para contención; índice de expresión si siempre se busca una clave.
- Nombres en minúsculas y `snake_case`: con mayúsculas obligan a comillas para siempre.
- `UNIQUE` admite varios `NULL`; desde la 15, `NULLS NOT DISTINCT`.
- `EXCLUDE USING gist` impide solapes (reservas); con igualdad requiere `btree_gist`.
- **No crea índices sobre las FK.** Agrégalos.

## Índices
| Tipo | Para |
|---|---|
| B-tree | Igualdad, rango, orden |
| Parcial `WHERE` | Subconjunto estable; la consulta debe repetir la condición |
| `INCLUDE` | Lectura solo por índice; depende de que `VACUUM` esté al día |
| GIN | `jsonb`, arreglos, texto completo, trigramas (`pg_trgm`) |
| GiST | Rangos, geometría, exclusión |
| BRIN | Tablas enormes cuyo orden físico sigue a la columna; diminuto, inútil si llegan desordenados |

`LIKE 'abc%'` usa un B-tree solo con colación `C` o `text_pattern_ops`. Desde la 18 el B-tree puede saltar la primera columna si tiene pocos valores: no reemplaza a un índice bien ordenado.

## Planes
`EXPLAIN (ANALYZE, BUFFERS)`. Señales: estimación muy lejos de lo real, `Rows Removed by Filter` alto, `Sort Method: external merge` (memoria), `Heap Fetches` alto, muchos `loops`. Columnas correlacionadas: `CREATE STATISTICS`. Para probar un índice sin crearlo: `hypopg`.

`pg_stat_statements` es imprescindible: `shared_preload_libraries` más `CREATE EXTENSION`.

## MVCC y vacuum
- `UPDATE` y `DELETE` dejan versiones muertas. Autovacuum las limpia; **no lo desactives**: en tablas grandes y activas, hazlo más frecuente por tabla (`autovacuum_vacuum_scale_factor = 0.02`).
- Lo que impide limpiar: transacciones largas, inactivas en transacción, slots de replicación abandonados. Vigila además la edad de `datfrozenxid`.
- `VACUUM FULL` bloquea todo. Usa `pg_repack` si está disponible. Desde la 19 revisa si su `REPACK` incorporado te sirve.
- Muchas actualizaciones: evita indexar columnas que cambian y baja `fillfactor` para favorecer actualizaciones HOT.

## Migraciones
```sql
SET lock_timeout = '3s';
CREATE INDEX CONCURRENTLY idx_pedidos_cliente ON pedidos (cliente_id, fecha);  -- fuera de transacción
```
Si falla, deja un índice `INVALID`: elimínalo y repite. En tabla particionada no se admite sobre la madre: créalo en la madre con `ON ONLY`, concurrente en cada partición, y adjúntalo.

| Cambio | Camino |
|---|---|
| Columna con valor por defecto constante | Instantáneo. Con valor volátil reescribe la tabla |
| `NOT NULL` | `CHECK (x IS NOT NULL) NOT VALID` → `VALIDATE` → `SET NOT NULL` → quitar el `CHECK` |
| FK o `CHECK` | `NOT VALID` y después `VALIDATE CONSTRAINT` |
| `UNIQUE` | Índice único concurrente y `ADD CONSTRAINT … USING INDEX` |
| `varchar(n)` a mayor o a `text` | Instantáneo |
| `int` a `bigint` | Reescribe: expandir y contraer |

El DDL es transaccional, salvo lo concurrente. Con Alembic: `with op.get_context().autocommit_block(): op.create_index(..., postgresql_concurrently=True)`.

## Concurrencia
Por defecto Read Committed. Repeatable Read y Serializable abortan con `40001`: reintenta. `FOR UPDATE SKIP LOCKED` para colas. `INSERT … ON CONFLICT` para *upsert*; con índice parcial hay que repetir su `WHERE`.

## Conexiones y memoria
Cada conexión es un proceso. Usa PgBouncer en modo transacción al pasar de cien o con muchas instancias. Puntos de partida, a medir: `shared_buffers` 25 % de la RAM; `effective_cache_size` 50–75 %; `random_page_cost` 1.1 en SSD; `work_mem` conservador, porque se aplica **por operación**, no por conexión. Fija `statement_timeout` e `idle_in_transaction_session_timeout` por rol.

## Seguridad
- App sin propiedad de tablas. `REVOKE CREATE ON SCHEMA public FROM PUBLIC` si la base viene de antes de la 15.
- RLS: el dueño queda exento salvo `FORCE ROW LEVEL SECURITY`; superusuarios siempre. Identidad con `set_config('app.tenant', …, true)`, local a la transacción. Envuelve funciones estables en `(SELECT …)` para que se evalúen una vez.
- `SECURITY DEFINER` con `SET search_path = ''` y `EXECUTE` revocado a `PUBLIC`.
- `scram-sha-256`; TLS con `sslmode=verify-full`.

## Telemetría sin TimescaleDB
PostgreSQL trae particiones, no compresión columnar ni agregados continuos. Si puedes usar TimescaleDB Community, lee `timescaledb.md`. Si no:
```sql
CREATE TABLE lecturas (
  dispositivo_id bigint NOT NULL REFERENCES dispositivos (id),
  medido_en      timestamptz NOT NULL,
  recibido_en    timestamptz NOT NULL DEFAULT now(),
  temperatura_c  double precision,
  PRIMARY KEY (dispositivo_id, medido_en)      -- debe incluir la columna de partición
) PARTITION BY RANGE (medido_en);

CREATE TABLE lecturas_2027_01 PARTITION OF lecturas
  FOR VALUES FROM ('2027-01-01 00:00+00') TO ('2027-02-01 00:00+00');
CREATE TABLE lecturas_resto PARTITION OF lecturas DEFAULT;  -- debe estar vacía: alerta si no lo está

CREATE TABLE lecturas_hora (
  dispositivo_id bigint, hora timestamptz,
  n bigint NOT NULL, suma double precision, minimo double precision, maximo double precision,
  PRIMARY KEY (dispositivo_id, hora)
);
-- Idempotente: recalcula una ventana que cubre los atrasos
INSERT INTO lecturas_hora
SELECT dispositivo_id, date_trunc('hour', medido_en, 'UTC'), count(temperatura_c),
       sum(temperatura_c), min(temperatura_c), max(temperatura_c)
FROM lecturas
WHERE medido_en >= date_trunc('hour', now(), 'UTC') - interval '3 hours'
GROUP BY 1, 2
ON CONFLICT (dispositivo_id, hora) DO UPDATE
SET n = EXCLUDED.n, suma = EXCLUDED.suma, minimo = EXCLUDED.minimo, maximo = EXCLUDED.maximo;
```
Automatiza con `pg_partman` (crear y retirar particiones) y `pg_cron` (resumen). Ingesta con `COPY`. Retención: `DETACH PARTITION … CONCURRENTLY` y `DROP`; ese modo no se admite si hay partición `DEFAULT`, así que elige entre ambas cosas. La FK de cada lectura tiene costo: en ingestas muy altas puede validarse antes de insertar, decisión que se deja escrita.

## Otras cargas
Vectores: `pgvector` con HNSW. Geografía: PostGIS. Búsqueda: `tsvector` con idioma explícito.

## Al auditar
- [ ] Versión, extensiones, `pg_stat_statements` activo
- [ ] FK sin índice; índices inválidos, duplicados y sin uso (también en réplicas)
- [ ] Tuplas muertas, último autovacuum, edad de transacciones
- [ ] Sesiones inactivas en transacción; slots sin consumidor
- [ ] Secuencias de 32 bits cerca del límite
- [ ] `timestamp` sin zona, `money`, `float` para dinero
- [ ] Rol de la app: ¿dueño o superusuario?
