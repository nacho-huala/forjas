-- Diagnóstico de MySQL 8.0+. Solo lectura. Para MariaDB usa mariadb.sql.
-- Probado en MySQL 8.0.46.
-- Uso: mysql --table --force NOMBRE_BASE < mysql.sql
-- Requiere SELECT sobre sys, performance_schema e information_schema.
SET SESSION max_execution_time = 60000;

SELECT '1. Versión y tamaño' AS seccion;
SELECT VERSION() AS version, DATABASE() AS base,
       ROUND(SUM(data_length + index_length) / 1048576, 1) AS mb
FROM information_schema.tables WHERE table_schema = DATABASE();

SELECT '2. Tiempo activo en días: las estadísticas empiezan ahí' AS seccion;
SELECT ROUND(variable_value / 86400, 1) AS dias FROM performance_schema.global_status WHERE variable_name = 'Uptime';

SELECT '3. Configuración principal' AS seccion;
SELECT variable_name, variable_value FROM performance_schema.global_variables WHERE variable_name IN
 ('innodb_buffer_pool_size','innodb_flush_log_at_trx_commit','sync_binlog','log_bin','binlog_format','max_connections',
  'transaction_isolation','sql_mode','slow_query_log','long_query_time','character_set_server','collation_server',
  'event_scheduler','local_infile','require_secure_transport','binlog_expire_logs_seconds') ORDER BY 1;

SELECT '4. Tablas más grandes' AS seccion;
SELECT table_name AS tabla, engine AS motor, table_rows AS filas_estimadas,
       ROUND(data_length / 1048576, 1) AS datos_mb, ROUND(index_length / 1048576, 1) AS indices_mb, table_collation AS colacion
FROM information_schema.tables WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE'
ORDER BY data_length + index_length DESC LIMIT 25;

SELECT '5. Tablas sin clave primaria o que no son InnoDB' AS seccion;
SELECT t.table_name AS tabla, t.engine AS motor, k.constraint_name IS NOT NULL AS tiene_pk
FROM information_schema.tables t LEFT JOIN information_schema.table_constraints k
  ON k.table_schema = t.table_schema AND k.table_name = t.table_name AND k.constraint_type = 'PRIMARY KEY'
WHERE t.table_schema = DATABASE() AND t.table_type = 'BASE TABLE' AND (k.constraint_name IS NULL OR t.engine <> 'InnoDB');

SELECT '6. Índices redundantes' AS seccion;
SELECT table_name AS tabla, redundant_index_name AS redundante, redundant_index_columns AS columnas,
       dominant_index_name AS cubierto_por, dominant_index_columns AS columnas_dominante
FROM sys.schema_redundant_indexes WHERE table_schema = DATABASE();

SELECT '7. Índices sin uso desde el arranque' AS seccion;
SELECT object_name AS tabla, index_name AS indice FROM sys.schema_unused_indexes WHERE object_schema = DATABASE();

SELECT '8. Autoincrementales cerca del límite' AS seccion;
SELECT table_name AS tabla, column_name AS columna, column_type AS tipo, ROUND(auto_increment_ratio * 100, 1) AS pct
FROM sys.schema_auto_increment_columns WHERE table_schema = DATABASE() AND auto_increment_ratio > 0.5;

SELECT '9. Mezcla de juegos de caracteres y colaciones' AS seccion;
SELECT character_set_name AS caracteres, collation_name AS colacion, COUNT(*) AS columnas
FROM information_schema.columns WHERE table_schema = DATABASE() AND collation_name IS NOT NULL GROUP BY 1, 2;

SELECT '10. Columnas en coma flotante: ninguna debería ser dinero' AS seccion;
SELECT table_name AS tabla, column_name AS columna, column_type AS tipo FROM information_schema.columns
WHERE table_schema = DATABASE() AND data_type IN ('float','double') LIMIT 50;

SELECT '11. Particiones' AS seccion;
SELECT table_name AS tabla, partition_method AS metodo, COUNT(*) AS particiones,
       SUBSTRING_INDEX(GROUP_CONCAT(partition_name ORDER BY partition_ordinal_position DESC), ',', 2) AS ultimas
FROM information_schema.partitions WHERE table_schema = DATABASE() AND partition_name IS NOT NULL GROUP BY 1, 2;

SELECT '12. Consultas con mayor tiempo acumulado' AS seccion;
SELECT ROUND(sum_timer_wait / 1e9) AS ms_total, count_star AS llamadas, ROUND(avg_timer_wait / 1e9, 2) AS ms_promedio,
       sum_rows_examined AS filas_examinadas, sum_rows_sent AS filas_devueltas, LEFT(digest_text, 120) AS consulta
FROM performance_schema.events_statements_summary_by_digest WHERE schema_name = DATABASE()
ORDER BY sum_timer_wait DESC LIMIT 20;

SELECT '13. Transacciones abiertas más antiguas' AS seccion;
SELECT trx_mysql_thread_id AS hilo, trx_state AS estado, trx_started AS inicio, trx_rows_locked AS filas_bloqueadas
FROM information_schema.innodb_trx ORDER BY trx_started LIMIT 10;

SELECT '14. Esperas por bloqueo en curso' AS seccion;
SELECT waiting_pid, blocking_pid, wait_age, locked_table FROM sys.innodb_lock_waits;
