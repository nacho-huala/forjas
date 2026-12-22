# TimescaleDB

Lee antes `postgresql.md`. Sintaxis probada con TimescaleDB 2.32.3 sobre PostgreSQL 16 el 2026-12-22.

## Primero: ¿puedes usarla?
**No viene incluida en PostgreSQL.** Es una extensión que se instala, se agrega a `shared_preload_libraries` y exige reiniciar. Y tiene dos ediciones:

| | Apache 2 | Community (licencia TSL) |
|---|---|---|
| Hypertables, `time_bucket`, `drop_chunks` | Sí | Sí |
| Compresión columnar | No | Sí |
| Agregados continuos | No | Sí |
| Políticas de retención y trabajos | No | Sí |
| `time_bucket_gapfill`, `locf` | No | Sí |

La TSL permite uso propio, también comercial, y restringe ofrecerla como servicio de base de datos. Confirma los términos si vas a revenderla.

| Alojamiento | Situación (confirmar) |
|---|---|
| Propio o contenedor | Community completa |
| Tiger Cloud | Community completa |
| Azure Database for PostgreSQL | Solo Apache 2 |
| Supabase | Retirada desde PostgreSQL 17 |
| Amazon RDS y Aurora | Históricamente no disponible |
| Paquetes de algunas distribuciones | A menudo solo Apache 2 |

Compruébalo:
```sql
SELECT name, default_version, installed_version FROM pg_available_extensions WHERE name = 'timescaledb';
SHOW timescaledb.license;   -- 'timescale' = Community; 'apache' = limitada
```
Con Apache 2 o sin la extensión: receta de particiones nativas en `postgresql.md`.

## Crear
```sql
CREATE TABLE lecturas (
  medido_en      timestamptz NOT NULL,
  dispositivo_id bigint NOT NULL,
  temperatura_c  double precision,
  humedad_pct    double precision,
  UNIQUE (dispositivo_id, medido_en)
) WITH (
  tsdb.hypertable,
  tsdb.partition_column = 'medido_en',
  tsdb.chunk_interval   = '1 day',
  tsdb.segmentby        = 'dispositivo_id',
  tsdb.orderby          = 'medido_en DESC'
);
```
En versiones anteriores a la 2.20: `create_hypertable('lecturas', by_range('medido_en', INTERVAL '1 day'))` y `ALTER TABLE … SET (timescaledb.compress, …)`. Desde la 2.23 la forma nueva crea sola una política de compresión: revísala antes de agregar otra.

- **Chunk:** por defecto 7 días. Ajusta para que los índices de los chunks recientes quepan en cerca del 25 % de la RAM.
- **`segmentby`:** la columna por la que se filtra, con al menos unas 100 filas por valor y chunk. Un identificador casi único arruina la compresión.
- **Claves únicas** deben incluir la columna de tiempo.
- Una tabla con columnas `vector` no combina bien con la compresión.

## Compresión
```sql
CALL remove_columnstore_policy('lecturas', if_exists => true);
CALL add_columnstore_policy('lecturas', after => INTERVAL '7 days');
```
`after` mayor que el atraso normal de los datos. Modificar lo comprimido es posible y más caro.

## Agregados continuos
```sql
CREATE MATERIALIZED VIEW lecturas_hora
WITH (timescaledb.continuous) AS
SELECT time_bucket('1 hour', medido_en) AS hora, dispositivo_id,
       count(temperatura_c) AS n, sum(temperatura_c) AS suma,
       min(temperatura_c) AS minimo, max(temperatura_c) AS maximo
FROM lecturas GROUP BY 1, 2
WITH NO DATA;

SELECT add_continuous_aggregate_policy('lecturas_hora',
  start_offset => INTERVAL '3 days', end_offset => INTERVAL '1 hour',
  schedule_interval => INTERVAL '30 minutes');
```
- Se pueden apilar: el diario sobre el horario. Guarda suma y conteo, no el promedio.
- Para incluir lo más reciente sin materializar: `ALTER MATERIALIZED VIEW … SET (timescaledb.materialized_only = false)`.
- Para días en hora local: `time_bucket('1 day', medido_en, 'America/Santiago')`.
- Se crean con `WITH NO DATA` si la migración corre en una transacción, y se rellenan después con `refresh_continuous_aggregate`.

## Retención
```sql
SELECT add_retention_policy('lecturas', INTERVAL '90 days');
```
**Trampa:** si el refresco abarca un período cuyo crudo ya se borró, el agregado de ese período también desaparece. Mantén `start_offset` **menor** que la retención del crudo. El agregado lleva su propia política.

## Consultar
Filtra por tiempo con límites comparables directamente contra la columna. `medido_en > now() - interval '1 day'` excluye chunks; envolver la columna en una función, no. Último valor: `SELECT DISTINCT ON (dispositivo_id) … ORDER BY dispositivo_id, medido_en DESC` con límite de tiempo, o una tabla aparte.

## Al auditar
- [ ] Edición, versión, y compatibilidad con la versión de PostgreSQL
- [ ] Chunks: cantidad, tamaño, y si hay fechas absurdas
- [ ] Compresión activa y proporción real
- [ ] Trabajos fallidos: `timescaledb_information.job_stats`
- [ ] Refresco frente a retención
- [ ] Consultas sin filtro temporal
- [ ] El respaldo restaura la extensión en la misma versión: `timescaledb_pre_restore()` y `timescaledb_post_restore()`
