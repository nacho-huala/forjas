# ClickHouse

Motor columnar para análisis y telemetría masiva. **No sustituye a la base transaccional:** sin transacciones habituales, unicidad ni claves foráneas, y modificar filas es caro. Va junto a ella. Ejemplos probados con la versión 26.12 embebida el 2026-12-22.

**Conviene** con cientos de millones de filas o más, que se agregan y casi no cambian. **No conviene** para buscar filas sueltas, ni si el volumen cabe bien en la base que ya existe.

## Diseñar
`ORDER BY` es la decisión principal: define orden físico, índice y compresión. De menor a mayor cardinalidad entre lo que más se filtra, y al final el tiempo.
```sql
CREATE TABLE lecturas (
  sitio          LowCardinality(String),
  dispositivo_id UInt32,
  medido_en      DateTime64(3, 'UTC') CODEC(DoubleDelta, ZSTD),
  temperatura_c  Float32 CODEC(Gorilla, ZSTD)
) ENGINE = MergeTree
PARTITION BY toYYYYMM(medido_en)
ORDER BY (sitio, dispositivo_id, medido_en)
TTL toDateTime(medido_en) + INTERVAL 90 DAY;
```
- La clave primaria **no garantiza unicidad**.
- `PARTITION BY` sirve para administrar y borrar, no para acelerar. Mensual casi siempre. Particionar por dispositivo genera miles de fragmentos y termina en errores.
- `LowCardinality` hasta unos 10.000 valores distintos. Evita `Nullable` si hay un valor por defecto claro.
- Tipos ajustados: aquí sí importa mucho.

## Escribir
- **Lotes grandes:** miles de filas como mínimo, idealmente 10.000 o más, y alrededor de una inserción por segundo. Muchas pequeñas producen `Too many parts`.
- Si no puedes agrupar en el cliente: `async_insert = 1` con `wait_for_async_insert = 1`.
- Reintenta con el **mismo** lote, idéntico; la deduplicación se comporta distinto en tablas replicadas y no replicadas.

## Duplicados y cambios
`ReplacingMergeTree(version)` elimina repetidos al fusionar, en un momento **no determinado**. Para leer exacto: `FINAL` o `argMax`. `ALTER TABLE … UPDATE/DELETE` reescribe bloques: excepcional, no parte del flujo.

## Preagregar
```sql
CREATE TABLE lecturas_hora (
  dispositivo_id UInt32, hora DateTime('UTC'),
  n SimpleAggregateFunction(sum, UInt64), suma SimpleAggregateFunction(sum, Float64),
  minimo SimpleAggregateFunction(min, Float32), maximo SimpleAggregateFunction(max, Float32)
) ENGINE = AggregatingMergeTree ORDER BY (dispositivo_id, hora);

CREATE MATERIALIZED VIEW lecturas_hora_mv TO lecturas_hora AS
SELECT dispositivo_id, toStartOfHour(medido_en) AS hora, count() AS n,
       sum(toFloat64(temperatura_c)) AS suma, min(temperatura_c) AS minimo, max(temperatura_c) AS maximo
FROM lecturas GROUP BY dispositivo_id, hora;
```
Se ejecuta con cada inserción y solo ve ese lote: no rellena el histórico y cuenta los duplicados. Al consultar vuelve a agregar: `SELECT hora, sum(suma) / sum(n) … GROUP BY hora`.

## Consultar
- Filtra por el prefijo de `ORDER BY`. Comprueba con `EXPLAIN indexes = 1` cuántos gránulos lee.
- Nunca `SELECT *`: cada columna es otro archivo.
- En `JOIN`, la tabla chica a la derecha; mejor aún, diccionarios.
- Límites por usuario: `max_execution_time`, `max_memory_usage`.

## Integrar
Carga desde una cola, o réplica desde la base transaccional por CDC. Define cuál es la fuente de verdad. Referencia: mejores prácticas en clickhouse.com/docs.

## Alternativas
**InfluxDB 3:** la edición Core es abierta y de un nodo, sin compactador, y está orientada a datos recientes; el histórico largo y la alta disponibilidad están en la comercial. **Prometheus:** métricas de infraestructura, no datos de negocio.

## Al auditar
- [ ] Partes activas por partición; inserciones chicas
- [ ] `ORDER BY` frente a los filtros reales
- [ ] Particiones demasiado finas
- [ ] Mutaciones pendientes o atascadas
- [ ] Compresión por columna; `Nullable` innecesarios
- [ ] Usuario `default` sin contraseña o expuesto
