# Transacciones y concurrencia

## Transacciones
- Una transacción es una **unidad de negocio**: todo o nada. Varios `commit` en una operación dejan estados a medias.
- Cortas. Nunca llames a un servicio externo ni esperes al usuario con una abierta: retiene bloqueos y, en motores multiversión, impide limpiar versiones viejas.
- Una lectura no necesita `commit` por higiene, pero sí **cerrar** su transacción: las que quedan "inactivas en transacción" son una causa clásica de bloat y bloqueos.
- Pon límites de tiempo a sentencias, bloqueos y transacciones inactivas.

## Aislamiento
| Nivel | Todavía permite |
|---|---|
| Read Committed | Lecturas que cambian dentro de la transacción; actualización perdida si lees y luego escribes |
| Repeatable Read / Snapshot | Según el motor, *write skew*: dos transacciones válidas por separado rompen una regla juntas |
| Serializable | Nada, a cambio de más bloqueos o de abortos que debes reintentar |

El nivel por defecto y su significado real varían por motor. Revisa la guía.

## Leer y después escribir
`SELECT saldo` → calcular en la app → `UPDATE` pierde cambios concurrentes. Opciones, de la más simple a la más costosa:
1. **Sentencia atómica con condición:** `UPDATE cuentas SET saldo = saldo - 100 WHERE id = 1 AND saldo >= 100`, y comprobar filas afectadas.
2. **Restricción** `UNIQUE` o `CHECK`, y manejar el error.
3. **Bloqueo optimista:** columna `version`. Bueno con pocos conflictos y ediciones largas.
4. **Bloqueo pesimista:** `SELECT … FOR UPDATE` (`UPDLOCK` en SQL Server). Bueno con muchos conflictos y transacciones cortas.
5. **Serializable** con reintentos.

## Deadlocks
Son normales en baja frecuencia: el motor aborta a uno y la app **reintenta la transacción completa**, con espera creciente y aleatoria. Para reducirlos: acceder a las filas en el mismo orden, transacciones cortas, índices que eviten bloquear de más (incluidas las FK) y lotes pequeños.

## Colas en la base
Válidas hasta un volumen considerable, y evitan otro sistema. Usa `FOR UPDATE SKIP LOCKED` (o `READPAST` en SQL Server), índice parcial sobre pendientes, reintentos contados, estado final de error y limpieza. El procesamiento debe ser idempotente.

Para avisar a otro sistema tras un cambio, usa el patrón *outbox*: guarda el evento en la misma transacción y publícalo después. Escribir en la base y en la cola por separado termina perdiendo uno.

## Cambios masivos
Por lotes de miles de filas, recorridos por clave, con `commit` entre lotes y una pausa si hay réplicas. Reanudable e idempotente.

## Diagnóstico
Busca quién **encabeza** la cadena de bloqueos: suele ser una transacción olvidada, no la consulta lenta que todos ven. Terminar una sesión ajena requiere aprobación: puede tardar en revertir y afecta a alguien.
