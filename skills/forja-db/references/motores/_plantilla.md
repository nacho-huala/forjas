# Motor sin guía propia

Para MariaDB ColumnStore, CockroachDB, DynamoDB, Cassandra, Redis, DuckDB, Firebird u otro. Investiga en la documentación oficial de **la versión en uso** y responde esto antes de proponer. Cita la fuente de cada límite; lo que no encuentres, queda como pendiente.

1. **Versión y soporte:** cuál, hasta cuándo, qué cambia por edición, licencia o proveedor.
2. **Almacenamiento:** ¿filas, columnas, documentos, clave-valor? ¿Qué define el orden físico? ¿Cómo afecta a la clave?
3. **Claves:** ¿genera ID? ¿Qué pasa con las aleatorias? ¿Garantiza unicidad? ¿Aplica e indexa las FK?
4. **Tipos con trampa:** fechas y zonas, decimales, cadena vacía frente a `NULL`, colación.
5. **Índices:** tipos, parciales, cobertura, creación en línea.
6. **Planes:** cómo ver el real, y si verlo ejecuta la consulta.
7. **Concurrencia:** aislamiento por defecto y qué permite; errores que se reintentan.
8. **Cambios de esquema:** ¿transaccionales? ¿Cuáles bloquean o reescriben?
9. **Telemetría:** partición, compresión, retención y agregados: ¿nativos, por extensión, o a construir?
10. **Respaldo:** en caliente, a un punto en el tiempo, y cómo restaurar.
11. **Seguridad:** qué viene abierto por defecto; roles; aislamiento por filas.
12. **Diagnóstico:** de dónde salen consultas costosas, índices sin uso, tamaños y bloqueos.
13. **Anti-patrones** que su documentación advierte.

En las distribuidas, agrega la clave de partición: cardinalidad, reparto, y qué consultas quedan imposibles o caras.

Si el proyecto seguirá usando ese motor, ofrece guardar el resultado como guía nueva de esta skill, con la estructura de las demás.
