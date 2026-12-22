-- Diagnóstico de TimescaleDB. Solo lectura. Ejecuta también postgresql.sql.
-- Probado en TimescaleDB 2.32.3, edición Community.
-- Uso: psql "$DATABASE_URL" -X -f timescaledb.sql
\pset pager off
BEGIN READ ONLY;
SET LOCAL statement_timeout = '60s';

\echo '== 1. Versión y edición (timescale = Community, apache = limitada)'
SELECT extversion, current_setting('timescaledb.license', true) AS edicion FROM pg_extension WHERE extname = 'timescaledb';

\echo '== 2. Hypertables'
SELECT h.hypertable_schema, h.hypertable_name, h.num_chunks, h.compression_enabled,
       d.column_name, d.time_interval,
       pg_size_pretty(hypertable_size(format('%I.%I', h.hypertable_schema, h.hypertable_name)::regclass)) AS tamano
FROM timescaledb_information.hypertables h
LEFT JOIN timescaledb_information.dimensions d
  ON (d.hypertable_schema, d.hypertable_name) = (h.hypertable_schema, h.hypertable_name) AND d.dimension_number = 1
ORDER BY hypertable_size(format('%I.%I', h.hypertable_schema, h.hypertable_name)::regclass) DESC;

\echo '== 3. Chunks: rango y compresión (rangos absurdos indican relojes malos)'
SELECT hypertable_name, count(*) AS chunks, count(*) FILTER (WHERE is_compressed) AS comprimidos,
       min(range_start) AS desde, max(range_end) AS hasta
FROM timescaledb_information.chunks GROUP BY 1 ORDER BY 2 DESC;

\echo '== 4. Configuración de compresión'
SELECT * FROM timescaledb_information.hypertable_columnstore_settings;

\echo '== 5. Trabajos y su último resultado'
SELECT j.job_id, j.proc_name, j.hypertable_name, j.schedule_interval, j.config,
       s.last_run_status, s.last_successful_finish, s.total_failures, s.next_start
FROM timescaledb_information.jobs j LEFT JOIN timescaledb_information.job_stats s USING (job_id)
WHERE j.job_id >= 1000 ORDER BY 1;

\echo '== 6. Agregados continuos'
SELECT view_schema, view_name, materialized_only, compression_enabled, hypertable_name
FROM timescaledb_information.continuous_aggregates;

\echo '== 7. Hypertables sin política de retención'
SELECT h.hypertable_schema, h.hypertable_name FROM timescaledb_information.hypertables h
WHERE NOT EXISTS (SELECT 1 FROM timescaledb_information.jobs j WHERE j.proc_name = 'policy_retention'
  AND (j.hypertable_schema, j.hypertable_name) = (h.hypertable_schema, h.hypertable_name));
ROLLBACK;
