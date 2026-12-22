# Índices y consultas

## Método
1. Encuentra lo que más tiempo **total** consume: 5 ms por un millón de llamadas pesa más que 3 s una vez al día.
2. Obtén el plan real con parámetros representativos.
3. Compara filas **estimadas y reales**. Una diferencia de 10 veces o más apunta a estadísticas, correlación entre columnas o parámetros, no a falta de índice.
4. Mira dónde se lee mucho para devolver poco.
5. Cambia **una** cosa y vuelve a medir.

Un recorrido completo no es un error en sí: es lo óptimo en tablas chicas o cuando se lee buena parte de ellas.

## Consultas que pueden usar índices
| Problema | En su lugar |
|---|---|
| `WHERE YEAR(fecha) = 2026` | `fecha >= '2026-01-01' AND fecha < '2027-01-01'` |
| `WHERE precio * 1.19 > 100` | `precio > 100 / 1.19` |
| `LIKE '%texto%'` | Índice de texto completo o trigramas |
| Columna **de texto** comparada con un número, o tipos/colaciones distintos en un `JOIN` | Igualar los tipos |
| `NOT IN (subconsulta)` con posibles `NULL` | `NOT EXISTS`: además, `NOT IN` puede devolver cero filas |
| `OR` entre columnas distintas | `UNION ALL` con ramas excluyentes, si el plan lo pide |
| `SELECT *` | Columnas necesarias: menos red, y permite índices de cobertura |
| `COUNT(*) > 0` | `EXISTS` |
| `BETWEEN` con fecha y hora | Intervalo semiabierto `>= … AND < …` |

La conversión implícita solo daña cuando convierte **la columna**. `id = '10'` con `id` entero suele convertir la constante y usar el índice; `codigo = 10` con `codigo` texto, no.

## Diseño de índices
- **Orden en compuestos:** igualdades primero, luego orden o rango. `(cliente_id, fecha)` sirve para un cliente en un período. Entre igualdades, primero la que comparten más consultas.
- Un índice `(a, b)` ya cubre las búsquedas por `a`: uno solo sobre `(a)` suele sobrar.
- **Cobertura** (`INCLUDE` donde exista): evita ir a la tabla en consultas muy frecuentes. Pocas columnas y estrechas.
- **Parcial o filtrado:** cuando se consulta una fracción estable, como `estado = 'pendiente'`.
- Baja cardinalidad por sí sola rara vez sirve; combinada o parcial, sí.
- **Cada índice cuesta** en escrituras, espacio, memoria y mantenimiento. Justifícalo con una consulta.
- Antes de borrar uno sin uso: comprueba que no respalde una restricción, cubre un ciclo de negocio y prueba primero a volverlo invisible o deshabilitarlo si el motor lo permite.
- Indexa las columnas FK. En `JOIN`, el índice importa en el lado que se busca repetidamente; no es una regla para toda columna unida.

## Paginación
`OFFSET` lee y descarta todo lo anterior. Para listas largas, por cursor:
```sql
SELECT id, fecha, total FROM pedidos
WHERE cliente_id = :c AND (fecha, id) < (:ultima_fecha, :ultimo_id)
ORDER BY fecha DESC, id DESC
LIMIT 20;
```
Necesita un orden único (de ahí el `id`) e índice `(cliente_id, fecha, id)`. SQL Server y Oracle no admiten `<` entre tuplas, y MySQL no lo aprovecha bien: usa `fecha <= :f AND (fecha < :f OR id < :i)`. `OFFSET` es aceptable con pocas páginas o si hay que saltar a una concreta. Evita el conteo total exacto en cada página.

## Lecturas pesadas
Orden: índice de cobertura → preagregado incremental → vista materializada con refresco definido → réplica de lectura → motor columnar. Cada preagregado declara cuánta demora tolera y cómo se recalcula si llega un dato tardío.

## Estadísticas
Actualízalas tras cargas masivas o cambios grandes. Si el plan cambia según el parámetro (un cliente enorme y miles pequeños), es sensibilidad a parámetros: cada guía de motor tiene su remedio. Las sugerencias (*hints*) fijan una decisión que envejece; son el último recurso, con comentario y fecha.
