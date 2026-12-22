-- Diagnóstico de SQL Server 2017+ y Azure SQL. Solo lectura: catálogos y vistas de administración.
-- Sintaxis revisada con un analizador; no ejecutado contra un servidor.
-- Uso: sqlcmd -S servidor -d base -i sqlserver.sql -W -s "|"
-- Requiere VIEW DATABASE STATE; las secciones 10 y 11 requieren VIEW SERVER STATE.
-- Los textos de consultas pueden contener valores: revísalos antes de compartir.
SET NOCOUNT ON;
SET LOCK_TIMEOUT 5000;

PRINT '== 1. Versión, edición y base';
SELECT CAST(SERVERPROPERTY('Edition') AS nvarchar(60)) AS edicion, CAST(SERVERPROPERTY('ProductVersion') AS nvarchar(30)) AS version_motor,
       d.compatibility_level, d.recovery_model_desc, d.is_read_committed_snapshot_on, d.is_query_store_on,
       d.is_auto_shrink_on, d.page_verify_option_desc, d.is_encrypted
FROM sys.databases AS d WHERE d.database_id = DB_ID();

PRINT '== 2. Tablas más grandes';
SELECT TOP (25) s.name AS esquema, t.name AS tabla,
       SUM(CASE WHEN p.index_id IN (0, 1) THEN p.row_count ELSE 0 END) AS filas,
       CAST(SUM(p.reserved_page_count) * 8 / 1024.0 AS decimal(18, 1)) AS reservado_mb,
       CAST(SUM(CASE WHEN p.index_id > 1 THEN p.used_page_count ELSE 0 END) * 8 / 1024.0 AS decimal(18, 1)) AS indices_mb
FROM sys.dm_db_partition_stats AS p
JOIN sys.tables AS t ON t.object_id = p.object_id JOIN sys.schemas AS s ON s.schema_id = t.schema_id
GROUP BY s.name, t.name ORDER BY SUM(p.reserved_page_count) DESC;

PRINT '== 3. Tablas sin clave primaria o sin índice agrupado';
SELECT s.name AS esquema, t.name AS tabla,
       OBJECTPROPERTY(t.object_id, 'TableHasPrimaryKey') AS tiene_pk, OBJECTPROPERTY(t.object_id, 'TableHasClustIndex') AS tiene_agrupado
FROM sys.tables AS t JOIN sys.schemas AS s ON s.schema_id = t.schema_id
WHERE OBJECTPROPERTY(t.object_id, 'TableHasPrimaryKey') = 0 OR OBJECTPROPERTY(t.object_id, 'TableHasClustIndex') = 0;

PRINT '== 4. Claves foráneas cuya primera columna no encabeza ningún índice';
SELECT OBJECT_SCHEMA_NAME(f.parent_object_id) AS esquema, OBJECT_NAME(f.parent_object_id) AS tabla, f.name AS restriccion,
       COL_NAME(c.parent_object_id, c.parent_column_id) AS columna
FROM sys.foreign_keys AS f JOIN sys.foreign_key_columns AS c ON c.constraint_object_id = f.object_id AND c.constraint_column_id = 1
WHERE NOT EXISTS (SELECT 1 FROM sys.index_columns AS i
                  WHERE i.object_id = c.parent_object_id AND i.column_id = c.parent_column_id AND i.key_ordinal = 1);

PRINT '== 5. Restricciones no confiables o deshabilitadas';
SELECT OBJECT_NAME(parent_object_id) AS tabla, name AS restriccion, is_disabled, is_not_trusted
FROM sys.foreign_keys WHERE is_not_trusted = 1 OR is_disabled = 1
UNION ALL
SELECT OBJECT_NAME(parent_object_id), name, is_disabled, is_not_trusted
FROM sys.check_constraints WHERE is_not_trusted = 1 OR is_disabled = 1;

PRINT '== 6. Índices con escrituras y sin lecturas desde el último arranque';
SELECT TOP (25) OBJECT_NAME(i.object_id) AS tabla, i.name AS indice, u.user_updates AS escrituras
FROM sys.indexes AS i JOIN sys.dm_db_index_usage_stats AS u
  ON u.object_id = i.object_id AND u.index_id = i.index_id AND u.database_id = DB_ID()
WHERE OBJECTPROPERTY(i.object_id, 'IsUserTable') = 1 AND i.type = 2 AND i.is_unique = 0
  AND u.user_seeks + u.user_scans + u.user_lookups = 0
ORDER BY u.user_updates DESC;

PRINT '== 7. Índices sugeridos por el motor: consolídalos, no los crees todos';
SELECT TOP (15) d.statement AS tabla, d.equality_columns, d.inequality_columns, d.included_columns,
       s.user_seeks, CAST(s.avg_user_impact AS decimal(5, 1)) AS impacto_pct
FROM sys.dm_db_missing_index_groups AS g
JOIN sys.dm_db_missing_index_group_stats AS s ON s.group_handle = g.index_group_handle
JOIN sys.dm_db_missing_index_details AS d ON d.index_handle = g.index_handle
WHERE d.database_id = DB_ID()
ORDER BY s.avg_total_user_cost * s.avg_user_impact * (s.user_seeks + s.user_scans) DESC;

PRINT '== 8. Tipos a revisar';
SELECT OBJECT_NAME(c.object_id) AS tabla, c.name AS columna, TYPE_NAME(c.user_type_id) AS tipo
FROM sys.columns AS c JOIN sys.tables AS t ON t.object_id = c.object_id
WHERE TYPE_NAME(c.user_type_id) IN ('datetime', 'smalldatetime', 'money', 'smallmoney', 'text', 'ntext', 'image', 'float', 'real')
ORDER BY 1, 2;

PRINT '== 9. Particiones y columnstore';
SELECT OBJECT_NAME(p.object_id) AS tabla, i.type_desc AS tipo_indice, COUNT(*) AS particiones, SUM(p.rows) AS filas
FROM sys.partitions AS p JOIN sys.indexes AS i ON i.object_id = p.object_id AND i.index_id = p.index_id
JOIN sys.tables AS t ON t.object_id = p.object_id
WHERE i.index_id IN (0, 1) GROUP BY p.object_id, i.type_desc HAVING COUNT(*) > 1 OR i.type_desc LIKE '%COLUMNSTORE%';

PRINT '== 10. Consultas en caché con mayor tiempo acumulado';
SELECT TOP (20) q.total_elapsed_time / 1000 AS ms_total, q.execution_count AS llamadas,
       q.total_elapsed_time / 1000 / q.execution_count AS ms_promedio, q.total_logical_reads / q.execution_count AS lecturas_promedio,
       LEFT(REPLACE(REPLACE(SUBSTRING(x.text, q.statement_start_offset / 2 + 1,
         (CASE q.statement_end_offset WHEN -1 THEN DATALENGTH(x.text) ELSE q.statement_end_offset END - q.statement_start_offset) / 2 + 1),
         CHAR(13), ' '), CHAR(10), ' '), 150) AS consulta
FROM sys.dm_exec_query_stats AS q CROSS APPLY sys.dm_exec_sql_text(q.sql_handle) AS x
ORDER BY q.total_elapsed_time DESC;

PRINT '== 11. Sesiones bloqueadas';
SELECT r.session_id, r.blocking_session_id, r.wait_type, r.wait_time AS espera_ms, r.command
FROM sys.dm_exec_requests AS r WHERE r.blocking_session_id <> 0;

PRINT '== 12. Miembros de roles altos';
SELECT r.name AS rol, m.name AS miembro FROM sys.database_role_members AS x
JOIN sys.database_principals AS r ON r.principal_id = x.role_principal_id
JOIN sys.database_principals AS m ON m.principal_id = x.member_principal_id
WHERE r.name IN ('db_owner', 'db_securityadmin', 'db_ddladmin');
