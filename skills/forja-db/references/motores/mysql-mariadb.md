# MySQL y MariaDB

Son motores distintos desde hace años: identifica cuál (`SELECT VERSION()`).

**Versiones (2026-12-22):**
- **MySQL:** LTS vigentes 8.4 y 9.7. **La 8.0 terminó en abril de 2026**; actualiza a 8.4, sin saltar LTS. Las versiones por calendario (26.x) son de innovación, con soporte corto.
- **MariaDB:** LTS vigentes 10.11, 11.4, 11.8 y 12.3. La 10.6 terminó en julio de 2026.

## Tipos y claves
- Solo **InnoDB**. La tabla se guarda ordenada por la PK, y cada índice secundario la contiene: PK corta y creciente, `BIGINT UNSIGNED AUTO_INCREMENT` o `BIGINT`.
- UUID: v7 en `BINARY(16)`; en MariaDB, tipo `UUID` nativo. `UUID_TO_BIN(x, 1)` de MySQL reordena v1, no lo uses con v7. Nunca `CHAR(36)` como PK.
- `utf8mb4`, no `utf8`. La misma colación en todo el esquema, o los `JOIN` fallan o pierden el índice. Las colaciones por defecto difieren entre ambos motores.
- `DATETIME(3)` en UTC. `TIMESTAMP` convierte según la zona de la sesión y, en MySQL, termina en 2038.
- `DECIMAL` para dinero. `CHECK` se ignoraba antes de MySQL 8.0.16.
- Modo estricto activo (`STRICT_TRANS_TABLES`): sin él, trunca datos en silencio.
- InnoDB **sí** crea índice para la FK.
- `UNIQUE` admite varios `NULL`.

## Índices y consultas
- `EXPLAIN ANALYZE` en MySQL; `ANALYZE FORMAT=JSON` en MariaDB. Ambos **ejecutan**. Señales: `type: ALL`, `Using filesort`, `Using temporary`, muchas filas examinadas.
- No hay índices parciales ni `INCLUDE`. Alternativa: columna generada indexada. MySQL además tiene índices de expresión.
- Índices invisibles (MySQL) o ignorados (`IGNORED`, MariaDB), para probar antes de borrar.
- `GROUP BY` no garantiza orden: agrega `ORDER BY`.
- Paginación por cursor: escribe la condición expandida, no la comparación de tuplas.
- JSON: sin índice directo; extrae a columna generada.

## Concurrencia
- Por defecto **Repeatable Read** con bloqueos de rango: un `UPDATE` sin índice bloquea casi toda la tabla. `READ COMMITTED` reduce bloqueos y deadlocks; requiere binlog por filas.
- Las lecturas comunes usan una foto; `SELECT … FOR UPDATE` lee lo último. Mezclarlas confunde.
- `SKIP LOCKED` para colas: MySQL 8.0+, MariaDB 10.6+.
- Último deadlock: `SHOW ENGINE INNODB STATUS`.
- *Upsert*: `INSERT … ON DUPLICATE KEY UPDATE`. No `REPLACE`, que borra e inserta, y activa los `ON DELETE CASCADE`.

## Migraciones
- El DDL **no es transaccional**: cada sentencia confirma. Una por migración facilita recuperarse.
- Declara lo que esperas, para que falle en vez de bloquear:
```sql
SET SESSION lock_wait_timeout = 5;
ALTER TABLE pedidos ADD COLUMN canal VARCHAR(20) NULL, ALGORITHM=INSTANT;
ALTER TABLE pedidos ADD INDEX idx_pedidos_cliente (cliente_id, fecha), ALGORITHM=INPLACE, LOCK=NONE;
```
- Cambiar tipo copia la tabla y bloquea escrituras. En tablas grandes: `gh-ost` o `pt-online-schema-change`; revisa sus límites con FK y disparadores. Un DDL largo retrasa las réplicas.

## Telemetría
Sin compresión columnar en InnoDB ni agregados continuos: se construyen.
```sql
CREATE TABLE lecturas (
  dispositivo_id BIGINT NOT NULL,
  medido_en      DATETIME(3) NOT NULL,
  temperatura_c  DOUBLE NULL,
  PRIMARY KEY (dispositivo_id, medido_en)        -- toda clave única incluye la columna de partición
) ENGINE=InnoDB
PARTITION BY RANGE COLUMNS (medido_en) (
  PARTITION p2027_01 VALUES LESS THAN ('2027-02-01'),
  PARTITION p2027_02 VALUES LESS THAN ('2027-03-01'),
  PARTITION p_futuro VALUES LESS THAN (MAXVALUE)
);
-- Crear la siguiente mientras p_futuro esté vacía
ALTER TABLE lecturas REORGANIZE PARTITION p_futuro INTO (
  PARTITION p2027_03 VALUES LESS THAN ('2027-04-01'),
  PARTITION p_futuro VALUES LESS THAN (MAXVALUE));
-- Retención
ALTER TABLE lecturas DROP PARTITION p2027_01;
```
- Una tabla particionada **no admite FK**, ni propias ni hacia ella. Valida en la ingesta y anótalo.
- La PK agrupa por dispositivo: rápida para leer uno; con muchísimos dispositivos, dispersa la escritura.
- Resumen: tabla `lecturas_hora` y un `EVENT` que recalcule las últimas horas. El programador (`event_scheduler`) debe estar activo, y solo en el primario.
- Carga: `INSERT` de varias filas o `LOAD DATA`.
- MariaDB: ColumnStore es un motor aparte para análisis; tablas versionadas por sistema para historial.
- Con miles de millones de filas y análisis frecuente, evalúa ClickHouse para el histórico.

## Operación
- `innodb_buffer_pool_size` 60–75 % en servidor dedicado. `innodb_flush_log_at_trx_commit=1` y `sync_binlog=1` si no se puede perder nada confirmado.
- Registro de consultas lentas con `long_query_time` de 0,5–1 s; en MySQL, el esquema `sys`.
- Respaldo: XtraBackup (MySQL), `mariadb-backup`, o `mysqldump --single-transaction` en bases chicas. Binlog para recuperar a un punto.

## Seguridad
`caching_sha2_password`. En 8.4 `mysql_native_password` viene deshabilitado, y en 9 fue eliminado: comprueba los conectores. Sin `GRANT ALL` ni `'%'` como host para la app. `local_infile` apagado si no se usa.

## Al auditar
- [ ] Motor y versión; soporte vigente
- [ ] Tablas sin PK, o que no son InnoDB
- [ ] Mezcla de colaciones; `utf8` de 3 bytes
- [ ] Índices redundantes y sin uso
- [ ] `AUTO_INCREMENT` cerca del máximo
- [ ] Modo estricto; binlog; `event_scheduler` si hay particiones
