# SQLite

Una biblioteca que escribe un archivo, no un servidor. Excelente para apps locales, móviles, escritorio, pruebas de un proceso, equipos en terreno y sitios de tráfico moderado en **una** máquina.

**No la uses si** varias máquinas escriben, o sobre carpetas de red: el bloqueo no es confiable y puede corromperse. Un escritor a la vez; lectores, muchos.

## Configuración
Varias opciones son **por conexión** y vienen apagadas por compatibilidad:
```sql
PRAGMA journal_mode = WAL;      -- persiste en el archivo; lectores y escritor conviven
PRAGMA foreign_keys = ON;       -- en CADA conexión, o las FK no se aplican
PRAGMA busy_timeout = 5000;     -- espera en vez de fallar de inmediato
PRAGMA synchronous = NORMAL;    -- razonable con WAL; FULL si no puedes perder lo último ante un corte de luz
```

## Tipos
- Sin `STRICT`, una columna `INTEGER` acepta texto. Créalas estrictas (3.37+): `CREATE TABLE t (…) STRICT;`
- `INTEGER PRIMARY KEY` ya es el `rowid` y crece solo. `AUTOINCREMENT` solo si no debe reutilizar números.
- No hay tipo fecha ni decimal: fecha en ISO-8601 UTC o entero en milisegundos, con una sola convención; dinero en entero de la unidad mínima.
- Booleano: `INTEGER CHECK (x IN (0,1))`.
- No crea índices para las FK. `UNIQUE` admite varios `NULL`.

## Consultas y escrituras
- `EXPLAIN QUERY PLAN`: busca `SCAN` donde esperabas `SEARCH`.
- Índices parciales y de expresión, sí. `PRAGMA optimize` antes de cerrar.
- **Agrupa escrituras en una transacción:** cada una por separado fuerza el disco. Es la mejora más grande y más simple.
- Abre con `BEGIN IMMEDIATE` si vas a escribir: evita el fallo al pasar de lectura a escritura.
- Un solo escritor en la app, con cola; varias conexiones de lectura.

## Migraciones
`ALTER TABLE` es limitado: agregar, renombrar, y eliminar columna (3.35+). Para lo demás: `foreign_keys = OFF`, transacción, tabla nueva, copiar, eliminar la vieja, renombrar, recrear índices y disparadores, `PRAGMA foreign_key_check`, confirmar. Versiona con `PRAGMA user_version`.

## Telemetría
Buen **búfer en el borde**: guarda en el equipo y envía cuando hay red.
- Tabla `(dispositivo_id, medido_en, …)` con PK compuesta y `WITHOUT ROWID`.
- Lotes cada 1–5 s. Marca de enviado, o posición del último envío.
- Retención: un archivo por mes, y se elimina el archivo. Si es una sola tabla, borra por lotes con `auto_vacuum = INCREMENTAL` definido **antes** de crear las tablas.
- En tarjetas SD, menos escrituras alargan su vida.

Como almacén central de muchas fuentes, usa otro motor.

## Respaldo y seguridad
- No copies el archivo mientras se escribe. `VACUUM INTO 'copia.db'` o la API de respaldo. En WAL, los datos recientes están en `-wal`.
- Replicación continua: Litestream.
- No hay usuarios: protegen los permisos del archivo. Para cifrar, SQLCipher o la extensión oficial de pago.

## Al auditar
- [ ] `integrity_check` y `foreign_key_check`
- [ ] ¿La app activa `foreign_keys` en cada conexión?
- [ ] WAL, `busy_timeout`, errores `database is locked`
- [ ] Un commit por fila
- [ ] Cómo se respalda, y dónde está el archivo
