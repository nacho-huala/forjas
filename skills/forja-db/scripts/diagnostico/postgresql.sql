-- Diagnóstico de PostgreSQL 13+. Solo lectura: catálogos y estadísticas, ninguna tabla propia.
-- Probado en PostgreSQL 16.
-- Uso: psql "$DATABASE_URL" -X -f postgresql.sql
-- Los textos de consultas pueden contener valores: revísalos antes de compartir.
\set ON_ERROR_STOP off
\pset pager off
BEGIN READ ONLY;
SET LOCAL statement_timeout = '60s';

\echo '== 1. Versión, tamaño y antigüedad de las estadísticas'
SELECT current_setting('server_version') AS version, current_database() AS base,
       pg_size_pretty(pg_database_size(current_database())) AS tamano,
       pg_is_in_recovery() AS es_replica, d.stats_reset AS estadisticas_desde,
       round(100.0 * d.blks_hit / nullif(d.blks_hit + d.blks_read, 0), 1) AS pct_cache, d.deadlocks
FROM pg_stat_database d WHERE d.datname = current_database();

\echo '== 2. Extensiones'
SELECT extname, extversion FROM pg_extension ORDER BY 1;

\echo '== 3. Configuración principal'
SELECT name, setting, unit, source FROM pg_settings
WHERE name IN ('max_connections','shared_buffers','effective_cache_size','work_mem','maintenance_work_mem',
  'random_page_cost','autovacuum','statement_timeout','idle_in_transaction_session_timeout','lock_timeout',
  'log_min_duration_statement','wal_level','archive_mode','shared_preload_libraries','password_encryption','ssl')
ORDER BY 1;

\echo '== 4. Tablas más grandes (las particiones aparecen por separado)'
SELECT c.oid::regclass AS tabla, pg_size_pretty(pg_total_relation_size(c.oid)) AS total,
       pg_size_pretty(pg_table_size(c.oid)) AS datos, pg_size_pretty(pg_indexes_size(c.oid)) AS indices,
       c.reltuples::bigint AS filas_estimadas
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE c.relkind IN ('r','m') AND n.nspname !~ '^(pg_|information_schema)'
ORDER BY pg_total_relation_size(c.oid) DESC LIMIT 25;

\echo '== 5. Tablas sin clave primaria'
SELECT c.oid::regclass AS tabla, c.reltuples::bigint AS filas_estimadas
FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE c.relkind IN ('r','p') AND NOT c.relispartition
  AND n.nspname !~ '^(pg_|information_schema|_timescaledb|timescaledb)'
  AND NOT EXISTS (SELECT 1 FROM pg_constraint k WHERE k.conrelid = c.oid AND k.contype = 'p')
ORDER BY 2 DESC LIMIT 25;

\echo '== 6. Claves foráneas sin índice que empiece por sus columnas'
SELECT k.conrelid::regclass AS tabla, k.conname AS restriccion, k.confrelid::regclass AS referencia,
       pg_size_pretty(pg_relation_size(k.conrelid)) AS tamano
FROM pg_constraint k
WHERE k.contype = 'f' AND k.conparentid = 0
  AND NOT EXISTS (
    SELECT 1 FROM pg_index i
    WHERE i.indrelid = k.conrelid AND i.indisvalid AND i.indpred IS NULL
      AND i.indnkeyatts >= cardinality(k.conkey)
      AND (SELECT array_agg(x ORDER BY x) FROM unnest((i.indkey::int2[])[0:cardinality(k.conkey) - 1]) x)
        = (SELECT array_agg(x ORDER BY x) FROM unnest(k.conkey) x))
ORDER BY pg_relation_size(k.conrelid) DESC LIMIT 25;

\echo '== 7. Índices inválidos'
SELECT indexrelid::regclass AS indice, indrelid::regclass AS tabla FROM pg_index WHERE NOT indisvalid;

\echo '== 8. Índices con definición duplicada'
SELECT indrelid::regclass AS tabla, array_agg(indexrelid::regclass) AS indices,
       pg_size_pretty(sum(pg_relation_size(indexrelid))) AS tamano
FROM pg_index
GROUP BY indrelid, indkey::text, indclass::text, indcollation::text, indoption::text, indnkeyatts,
         coalesce(pg_get_expr(indexprs, indrelid), ''), coalesce(pg_get_expr(indpred, indrelid), '')
HAVING count(*) > 1;

\echo '== 9. Índices sin lecturas desde el último reinicio de estadísticas (revisa también las réplicas)'
SELECT s.relid::regclass AS tabla, s.indexrelid::regclass AS indice,
       pg_size_pretty(pg_relation_size(s.indexrelid)) AS tamano
FROM pg_stat_user_indexes s JOIN pg_index i USING (indexrelid)
WHERE s.idx_scan = 0 AND NOT i.indisunique AND NOT i.indisreplident
  AND NOT EXISTS (SELECT 1 FROM pg_constraint k WHERE k.conindid = s.indexrelid)
ORDER BY pg_relation_size(s.indexrelid) DESC LIMIT 25;

\echo '== 10. Tablas con muchos recorridos completos'
SELECT relid::regclass AS tabla, seq_scan, seq_tup_read, idx_scan, n_live_tup
FROM pg_stat_user_tables WHERE seq_scan > 0 AND n_live_tup > 10000
ORDER BY seq_tup_read DESC LIMIT 15;

\echo '== 11. Versiones muertas y vacuum'
SELECT relid::regclass AS tabla, n_live_tup, n_dead_tup,
       round(100.0 * n_dead_tup / nullif(n_live_tup + n_dead_tup, 0), 1) AS pct_muertas,
       last_autovacuum, last_autoanalyze
FROM pg_stat_user_tables WHERE n_dead_tup > 1000 ORDER BY n_dead_tup DESC LIMIT 15;

\echo '== 12. Edad de transacciones (alerta mucho antes de 2.000 millones)'
SELECT datname, age(datfrozenxid) AS edad FROM pg_database ORDER BY 2 DESC LIMIT 5;

\echo '== 13. Secuencias cerca del límite'
SELECT schemaname, sequencename, data_type, last_value, max_value,
       round(100.0 * last_value / max_value, 1) AS pct
FROM pg_sequences WHERE last_value IS NOT NULL AND last_value > max_value * 0.5 ORDER BY pct DESC LIMIT 15;

\echo '== 14. Tipos a revisar'
SELECT a.attrelid::regclass AS tabla, a.attname AS columna, format_type(a.atttypid, a.atttypmod) AS tipo
FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE a.attnum > 0 AND NOT a.attisdropped AND c.relkind IN ('r','p') AND NOT c.relispartition
  AND n.nspname !~ '^(pg_|information_schema|_timescaledb|timescaledb)'
  AND a.atttypid IN ('timestamp'::regtype, 'money'::regtype, 'json'::regtype, 'timetz'::regtype)
ORDER BY 1, 2 LIMIT 50;

\echo '== 15. Restricciones sin validar'
SELECT conrelid::regclass AS tabla, conname FROM pg_constraint WHERE NOT convalidated;

\echo '== 16. Sesiones por estado'
SELECT state, count(*) AS sesiones, max(now() - xact_start) AS transaccion_mas_larga
FROM pg_stat_activity WHERE datname = current_database() GROUP BY 1 ORDER BY 2 DESC;

\echo '== 17. Bloqueos en curso'
SELECT a.pid, pg_blocking_pids(a.pid) AS bloqueado_por, now() - a.query_start AS espera, left(a.query, 80) AS consulta
FROM pg_stat_activity a WHERE cardinality(pg_blocking_pids(a.pid)) > 0;

\echo '== 18. Slots de replicación'
SELECT slot_name, active, restart_lsn FROM pg_replication_slots;

\echo '== 19. Roles con privilegios altos'
SELECT rolname, rolsuper, rolcreaterole, rolcreatedb, rolbypassrls, rolcanlogin
FROM pg_roles WHERE (rolsuper OR rolbypassrls OR rolcreaterole) AND rolname !~ '^pg_';

\echo '== 20. Consultas con mayor tiempo acumulado'
SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'pg_stat_statements')
   AND current_setting('shared_preload_libraries') LIKE '%pg_stat_statements%' AS tiene_pgss \gset
\if :tiene_pgss
SELECT round(total_exec_time::numeric) AS ms_total, calls, round(mean_exec_time::numeric, 2) AS ms_promedio,
       rows, shared_blks_read, left(regexp_replace(query, '\s+', ' ', 'g'), 120) AS consulta
FROM pg_stat_statements WHERE dbid = (SELECT oid FROM pg_database WHERE datname = current_database())
ORDER BY total_exec_time DESC LIMIT 20;
\else
\echo 'pg_stat_statements no está activo: sin él no se sabe qué consultas pesan más.'
\endif
ROLLBACK;
