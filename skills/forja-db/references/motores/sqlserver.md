# SQL Server y Azure SQL

Escrita desde documentación; los ejemplos no se ejecutaron contra un servidor. Pruébalos en tu versión.

**Versiones:** la actual es 2025 (17.x). 2016 terminó su soporte extendido en julio de 2026; 2017 termina en octubre de 2027. Confirma el ciclo de vida en Microsoft Learn.

## La edición decide
| (2025) | Enterprise | Standard | Express |
|---|---|---|---|
| Tamaño máximo por base | 524 PB | 524 PB | 50 GB |
| Índices en línea | Sí | **No** | **No** |
| Columnstore, particiones, compresión, Query Store, RLS | Sí | Sí | Sí |
| SQL Server Agent | Sí | Sí | **No** |
| TDE, CDC | Sí | Sí | **No** |

Standard limita memoria a 256 GB y cómputo a 32 núcleos. Developer es para desarrollo, no producción. En Express, los trabajos programados van en el Programador de tareas, cron o la app. Azure SQL Database sí admite índices en línea, y no trae Agent.
```sql
SELECT SERVERPROPERTY('Edition') AS edicion, SERVERPROPERTY('ProductVersion') AS version;
```

## Tipos y claves
- La PK crea por defecto el **índice agrupado**, que define el orden físico y se copia en los demás índices. Que sea estrecho, creciente y estable: `bigint IDENTITY`.
- `NEWID()` como agrupado fragmenta. Usa `NEWSEQUENTIALID()`, o PK no agrupada sobre el GUID y agrupado sobre otra columna. SQL Server ordena los GUID de forma propia: un UUIDv7 no queda en orden temporal dentro de `uniqueidentifier`.
- `datetime2(3)` en UTC (`SYSUTCDATETIME()`), o `datetimeoffset` si importa el desfase. No `datetime`. `timestamp`/`rowversion` **no es una fecha**: es un contador para bloqueo optimista.
- `decimal`, no `money`, cuyos cálculos intermedios pierden precisión.
- `nvarchar` para texto internacional, o `varchar` con colación UTF-8. `varchar(max)` solo si hace falta.
- `UNIQUE` admite **un solo** `NULL`. Para varios: índice único filtrado `WHERE x IS NOT NULL`.
- No crea índices sobre las FK.

## Consultas
- **Conversión implícita:** los ORM envían `nvarchar`. Contra una columna `varchar`, según la colación, convierte la columna y recorre la tabla. Tipa el parámetro. Busca `CONVERT_IMPLICIT` en el plan.
- **Sensibilidad a parámetros:** plan guardado bueno para un valor y malo para otro. Opciones: índice que sirva a ambos, `OPTION (RECOMPILE)` en consultas poco frecuentes, `OPTIMIZE FOR`; desde 2022 el motor puede guardar varios planes con nivel de compatibilidad 160.
- **Query Store** activado: historial de planes, para detectar regresiones y forzar uno anterior mientras se corrige.
- `INCLUDE` para eliminar *Key Lookup* frecuentes. Índices filtrados: con parámetros pueden no usarse.
- `SET STATISTICS IO, TIME ON` para medir lecturas lógicas.
- Variables de tabla con muchas filas: mejor tabla temporal con índice. Funciones escalares por fila: conviértelas a función de tabla en línea.
- `MERGE` tiene un historial de errores y carreras: para *upsert*, `UPDATE` con `UPDLOCK, SERIALIZABLE` y luego `INSERT`, dentro de una transacción.

## Concurrencia
Por defecto, en instalaciones propias, los lectores bloquean a los escritores. Evalúa `READ_COMMITTED_SNAPSHOT ON`, que ya viene así en Azure SQL: usa almacén de versiones y puede cambiar código que dependía del bloqueo. **`NOLOCK` no es una optimización**: puede leer filas duplicadas, omitidas o nunca confirmadas. En 2025, *optimized locking* reduce bloqueos y requiere ADR.

## Migraciones
- `CREATE INDEX … WITH (ONLINE = ON)` solo en Enterprise y Azure SQL. En Standard: ventana, y `SORT_IN_TEMPDB = ON`.
- `SET LOCK_TIMEOUT` y `SET XACT_ABORT ON`.
- Columna `NOT NULL` con valor por defecto constante: solo metadatos en Enterprise; en las demás actualiza todas las filas.
- FK y `CHECK` con `WITH NOCHECK` quedan **no confiables** y el optimizador las ignora: después, `ALTER TABLE … WITH CHECK CHECK CONSTRAINT …`.
- El DDL es transaccional en su mayoría.

## Telemetría
Para volumen moderado, tabla con agrupado `(medido_en, dispositivo_id)` y partición. Para volumen alto y análisis, **columnstore agrupado**:
```sql
CREATE PARTITION FUNCTION pf_mes (datetime2(3))
  AS RANGE RIGHT FOR VALUES ('2027-01-01', '2027-02-01', '2027-03-01');
CREATE PARTITION SCHEME ps_mes AS PARTITION pf_mes ALL TO ([PRIMARY]);

CREATE TABLE dbo.lecturas (
  medido_en      datetime2(3) NOT NULL,
  dispositivo_id bigint       NOT NULL,
  temperatura_c  real         NULL
) ON ps_mes (medido_en);

CREATE CLUSTERED COLUMNSTORE INDEX cci_lecturas ON dbo.lecturas ON ps_mes (medido_en);
CREATE NONCLUSTERED INDEX ix_lecturas ON dbo.lecturas (dispositivo_id, medido_en) ON ps_mes (medido_en);
```
- Los lotes de **102.400 filas o más** por partición entran directo comprimidos; los menores pasan por un almacén intermedio. Usa `SqlBulkCopy` o `bcp`.
- Al menos un millón de filas por partición, o la compresión rinde poco.
- Si llegan lecturas sueltas: tabla de entrada común y traspaso periódico.
- **Ventana deslizante:** crea por adelantado la próxima partición, mientras esté vacía:
```sql
ALTER PARTITION SCHEME ps_mes NEXT USED [PRIMARY];
ALTER PARTITION FUNCTION pf_mes() SPLIT RANGE ('2027-04-01');
TRUNCATE TABLE dbo.lecturas WITH (PARTITIONS (1));   -- retención; confirma el número antes
```
- `DATE_BUCKET(MINUTE, 5, medido_en)` desde 2022. No hay agregados continuos: tabla de resumen y trabajo de Agent que recalcule una ventana.
- Contención en la última página con muchas inserciones simultáneas: `OPTIMIZE_FOR_SEQUENTIAL_KEY = ON`.

## Operación
- `max server memory` configurado; `MAXDOP` y `cost threshold for parallelism` revisados (5 es muy bajo hoy). `tempdb` con varios archivos iguales.
- Modelo **FULL** exige respaldos de log, o el log crece hasta llenar el disco. `DBCC CHECKDB` periódico.
- No uses `AUTO_SHRINK` ni reduzcas archivos como rutina. Estadísticas al día importan más que desfragmentar por calendario.
- Herramientas útiles de la comunidad: scripts de mantenimiento de Ola Hallengren, First Responder Kit.

## Seguridad
Autenticación integrada o Entra ID antes que cuentas SQL. App sin `db_owner`. RLS con política de seguridad. `Always Encrypted` para que ni el administrador lea. `xp_cmdshell` apagado.

## Al auditar
- [ ] Edición, nivel de compatibilidad, Query Store
- [ ] Modelo de recuperación frente a respaldos de log
- [ ] Tablas sin índice agrupado (*heaps*) con registros reenviados
- [ ] `CONVERT_IMPLICIT`, *lookups*, restricciones no confiables
- [ ] Esperas dominantes; `NOLOCK` repartido por el código
- [ ] Índices sugeridos: consolida, no los crees todos
