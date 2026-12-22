-- Diagnóstico de Oracle 12.2+. Solo lectura, sobre el esquema del usuario conectado.
-- Sintaxis revisada con un analizador; no ejecutado contra un servidor.
-- Uso: sqlplus -L usuario@servicio @oracle.sql
-- No consulta AWR ni ASH, que requieren Diagnostics Pack. La sección 6 necesita SELECT sobre V$SQL.
SET LINESIZE 200 PAGESIZE 200 TRIMSPOOL ON FEEDBACK ON

PROMPT == 1. Version
SELECT banner FROM v$version;

PROMPT == 2. Segmentos mas grandes
SELECT segment_name, segment_type, ROUND(SUM(bytes) / 1048576, 1) AS mb
FROM user_segments GROUP BY segment_name, segment_type ORDER BY SUM(bytes) DESC FETCH FIRST 25 ROWS ONLY;

PROMPT == 3. Tablas sin clave primaria y edad de sus estadisticas
SELECT t.table_name, t.num_rows, t.last_analyzed FROM user_tables t
WHERE NOT EXISTS (SELECT 1 FROM user_constraints c WHERE c.table_name = t.table_name AND c.constraint_type = 'P')
ORDER BY t.num_rows DESC NULLS LAST;

PROMPT == 4. Claves foraneas cuya primera columna no encabeza ningun indice
SELECT c.table_name, c.constraint_name, k.column_name
FROM user_constraints c JOIN user_cons_columns k ON k.constraint_name = c.constraint_name AND k.position = 1
WHERE c.constraint_type = 'R'
  AND NOT EXISTS (SELECT 1 FROM user_ind_columns i
                  WHERE i.table_name = c.table_name AND i.column_name = k.column_name AND i.column_position = 1);

PROMPT == 5. Indices inutilizables y objetos invalidos
SELECT 'INDICE' AS tipo, index_name AS nombre, status FROM user_indexes WHERE status = 'UNUSABLE'
UNION ALL
SELECT object_type, object_name, status FROM user_objects WHERE status <> 'VALID';

PROMPT == 6. SQL con mayor tiempo acumulado
SELECT ROUND(elapsed_time / 1000) AS ms_total, executions, ROUND(elapsed_time / 1000 / NULLIF(executions, 0), 2) AS ms_promedio,
       buffer_gets, SUBSTR(sql_text, 1, 100) AS consulta
FROM v$sql WHERE parsing_schema_name = USER ORDER BY elapsed_time DESC FETCH FIRST 20 ROWS ONLY;

PROMPT == 7. Tablas particionadas
SELECT table_name, partitioning_type, partition_count, interval FROM user_part_tables;
EXIT
