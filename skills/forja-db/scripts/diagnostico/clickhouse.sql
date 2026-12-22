-- Diagnóstico de ClickHouse. Solo lectura.
-- Probado en ClickHouse 26.12, salvo la consulta 6.
-- Uso: clickhouse-client --readonly 1 --multiquery < clickhouse.sql
SELECT version() AS version, uptime() AS segundos_activo;

-- 1. Tablas: tamaño, compresión y partes activas
SELECT database, table, sum(rows) AS filas, formatReadableSize(sum(bytes_on_disk)) AS en_disco,
       round(sum(data_uncompressed_bytes) / nullIf(sum(data_compressed_bytes), 0), 1) AS compresion,
       count() AS partes, uniqExact(partition) AS particiones
FROM system.parts WHERE active AND database NOT IN ('system') GROUP BY database, table ORDER BY sum(bytes_on_disk) DESC LIMIT 25;

-- 2. Particiones con demasiadas partes: inserciones pequeñas o partición muy fina
SELECT database, table, partition, count() AS partes, sum(rows) AS filas
FROM system.parts WHERE active AND database NOT IN ('system') GROUP BY database, table, partition HAVING partes > 100 ORDER BY partes DESC LIMIT 25;

-- 3. Claves de orden y partición, para comparar con los filtros reales
SELECT database, name, engine, partition_key, sorting_key FROM system.tables
WHERE database NOT IN ('system', 'INFORMATION_SCHEMA', 'information_schema') AND engine LIKE '%MergeTree%';

-- 4. Columnas que más ocupan
SELECT database, table, name, type, formatReadableSize(data_compressed_bytes) AS comprimido,
       round(data_uncompressed_bytes / nullIf(data_compressed_bytes, 0), 1) AS compresion
FROM system.columns WHERE database NOT IN ('system') AND data_compressed_bytes > 0 ORDER BY data_compressed_bytes DESC LIMIT 25;

-- 5. Mutaciones sin terminar
SELECT database, table, command, create_time, parts_to_do, latest_fail_reason FROM system.mutations WHERE NOT is_done;

-- 6. Consultas con mayor tiempo acumulado, última semana (falla si query_log no existe)
SELECT sum(query_duration_ms) AS ms_total, count() AS llamadas, sum(read_rows) AS filas_leidas,
       formatReadableSize(max(memory_usage)) AS memoria_max, substring(any(normalizeQuery(query)), 1, 120) AS consulta
FROM system.query_log WHERE type = 'QueryFinish' AND event_date >= today() - 7
GROUP BY normalized_query_hash ORDER BY ms_total DESC LIMIT 20;
