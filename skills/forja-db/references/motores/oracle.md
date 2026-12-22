# Oracle Database

Escrita desde documentación; los ejemplos no se ejecutaron contra un servidor.

**Versiones:** 19c, la de largo plazo más instalada, y 26ai, que sucede a 23ai. La edición Free sirve para aprender y proyectos pequeños: 2 CPU, 2 GB de RAM y 12 GB de datos.

## Antes que nada: licencias
Usar una función puede generar un cobro aunque la base lo permita. **Confirma con quien administra el contrato antes de usar o consultar:**
- *Diagnostics* y *Tuning Pack*: AWR, ASH, ADDM. Incluye leer vistas `DBA_HIST_*` y `V$ACTIVE_SESSION_HISTORY`.
- *Partitioning*, *Advanced Compression*, *In-Memory*, *Active Data Guard*: opciones de Enterprise.

El diagnóstico de esta skill evita esas vistas. Sin los paquetes: Statspack.

## Tipos y claves
- `''` **es** `NULL`. Cambia comparaciones, `NOT NULL` y migraciones desde otros motores.
- `NUMBER(p,s)`; `VARCHAR2(n CHAR)` para contar caracteres y no bytes.
- `DATE` incluye hora, sin zona. Usa `TIMESTAMP WITH TIME ZONE`, o UTC explícito.
- `GENERATED ALWAYS AS IDENTITY` (12c+). Con mucha inserción simultánea, `CACHE` alto en la secuencia.
- `BOOLEAN` en SQL desde 23ai; antes `NUMBER(1)` o `CHAR(1)` con `CHECK`.
- **FK sin índice:** borrar o cambiar la clave del padre bloquea la tabla hija. Indexa.
- `UNIQUE` de una columna admite varios `NULL`; una fila con todas las columnas nulas no entra al B-tree, y `IS NULL` no lo usa.

## Consultas
- Plan real: `/*+ GATHER_PLAN_STATISTICS */` y `DBMS_XPLAN.DISPLAY_CURSOR(FORMAT => 'ALLSTATS LAST')`. `EXPLAIN PLAN` solo estima.
- **Variables de enlace siempre:** los literales saturan el *shared pool* con análisis repetidos.
- Estadísticas con `DBMS_STATS`; histogramas donde los datos son dispares; líneas base de SQL para estabilizar un plan.
- Paginación: `FETCH FIRST n ROWS ONLY` con condición por clave.
- PL/SQL: `BULK COLLECT … LIMIT` y `FORALL`, no fila por fila.
- Índices de mapa de bits: solo en almacenes de datos. Con escrituras simultáneas bloquean de más.

## Concurrencia
Los lectores no bloquean. `ORA-01555` indica consulta muy larga o *undo* insuficiente. `SELECT … FOR UPDATE SKIP LOCKED` para colas. Un DDL hace `COMMIT` implícito, antes y después.

## Migraciones
- `CREATE INDEX … ONLINE` y `DBMS_REDEFINITION`: en línea en Enterprise; confirma en Standard.
- `ALTER SESSION SET ddl_lock_timeout = 5`.
- `SET UNUSED` y eliminar físicamente después. Restricciones: `ENABLE NOVALIDATE` y luego `VALIDATE`.
- Índices invisibles para probar.

## Telemetría
Con la opción de particionamiento, por intervalo, se crean solas:
```sql
CREATE TABLE lecturas (
  medido_en      TIMESTAMP(3) NOT NULL,
  dispositivo_id NUMBER(19)   NOT NULL,
  temperatura_c  BINARY_DOUBLE,
  CONSTRAINT pk_lecturas PRIMARY KEY (dispositivo_id, medido_en) USING INDEX LOCAL
) PARTITION BY RANGE (medido_en) INTERVAL (NUMTODSINTERVAL(1, 'DAY'))
( PARTITION p_inicial VALUES LESS THAN (TIMESTAMP '2027-01-01 00:00:00') );
```
Retención: `ALTER TABLE … DROP PARTITION FOR (…)`; la inicial no se puede eliminar en algunas versiones. Índices locales, para que el borrado no invalide los globales. Resúmenes con vistas materializadas o `DBMS_SCHEDULER`. Carga con `INSERT /*+ APPEND */` o SQL*Loader. Sin la opción: tablas por mes tras una vista `UNION ALL`, o borrado por lotes.

## Operación y seguridad
RMAN en `ARCHIVELOG`, con restauración probada; Data Guard para continuidad. Las cuentas de aplicación no son dueñas del esquema. VPD para filas. Parches trimestrales.

## Al auditar
- [ ] Edición, opciones y paquetes **usados** frente a contratados (`DBA_FEATURE_USAGE_STATISTICS`)
- [ ] FK sin índice, objetos inválidos, índices `UNUSABLE`
- [ ] SQL casi idéntico con literales
- [ ] Estadísticas antiguas
- [ ] Modo `ARCHIVELOG` y último respaldo RMAN
