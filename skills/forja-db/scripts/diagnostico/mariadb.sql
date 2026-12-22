-- Diagnóstico de MariaDB 10.6+. Solo lectura.
-- Probado en MariaDB 10.11.
-- Uso: mariadb --table --force NOMBRE_BASE < mariadb.sql
-- Las secciones 7 y 12 necesitan performance_schema=ON (viene apagado); si no, salen vacías.
SET SESSION max_statement_time = 60;

SELECT '1. Versión y tamaño' AS seccion;
SELECT VERSION() AS version, DATABASE() AS base,
       ROUND(SUM(data_length + index_length) / 1048576, 1) AS mb
FROM information_schema.tables WHERE table_schema = DATABASE();

SELECT '2. Tiempo activo en días y performance_schema' AS seccion;
SELECT ROUND(variable_value / 86400, 1) AS dias, @@performance_schema AS performance_schema
FROM information_schema.global_status WHERE variable_name = 'UPTIME';

SELECT '3. Configuración principal' AS seccion;
SELECT variable_name, variable_value FROM information_schema.global_variables WHERE variable_name IN
 ('INNODB_BUFFER_POOL_SIZE','INNODB_FLUSH_LOG_AT_TRX_COMMIT','SYNC_BINLOG','LOG_BIN','BINLOG_FORMAT','MAX_CONNECTIONS',
  'TX_ISOLATION','SQL_MODE','SLOW_QUERY_LOG','LONG_QUERY_TIME','CHARACTER_SET_SERVER','COLLATION_SERVER',
  'EVENT_SCHEDULER','LOCAL_INFILE','EXPIRE_LOGS_DAYS') ORDER BY 1;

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

SELECT '6. Índices cuyo prefijo ya cubre otro índice' AS seccion;
WITH i AS (
  SELECT table_name, index_name, MIN(non_unique) AS no_unico,
         CONCAT(GROUP_CONCAT(CONCAT(column_name, IFNULL(CONCAT('(', sub_part, ')'), '')) ORDER BY seq_in_index), ',') AS cols
  FROM information_schema.statistics WHERE table_schema = DATABASE() AND index_type = 'BTREE' GROUP BY 1, 2)
SELECT a.table_name AS tabla, a.index_name AS redundante, a.cols AS columnas, b.index_name AS cubierto_por, b.cols AS columnas_dominante
FROM i a JOIN i b ON a.table_name = b.table_name AND a.index_name <> b.index_name
WHERE a.no_unico = 1 AND LEFT(b.cols, CHAR_LENGTH(a.cols)) = a.cols
  AND (a.cols <> b.cols OR b.no_unico = 0 OR a.index_name > b.index_name);

SELECT '7. Índices sin uso desde el arranque' AS seccion;
SELECT object_name AS tabla, index_name AS indice FROM performance_schema.table_io_waits_summary_by_index_usage
WHERE object_schema = DATABASE() AND index_name IS NOT NULL AND index_name <> 'PRIMARY' AND count_star = 0;

SELECT '8. Autoincrementales: compara con el máximo del tipo' AS seccion;
SELECT t.table_name AS tabla, c.column_name AS columna, c.column_type AS tipo, t.auto_increment AS siguiente
FROM information_schema.tables t JOIN information_schema.columns c
  ON c.table_schema = t.table_schema AND c.table_name = t.table_name AND c.extra LIKE '%auto_increment%'
WHERE t.table_schema = DATABASE() ORDER BY t.auto_increment DESC LIMIT 25;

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
SELECT r.trx_mysql_thread_id AS espera, b.trx_mysql_thread_id AS bloquea, b.trx_started AS bloquea_desde
FROM information_schema.innodb_lock_waits w
JOIN information_schema.innodb_trx r ON r.trx_id = w.requesting_trx_id
JOIN information_schema.innodb_trx b ON b.trx_id = w.blocking_trx_id;
