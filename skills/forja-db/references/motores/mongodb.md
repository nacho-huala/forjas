# MongoDB

Escrita desde documentación; los ejemplos no se ejecutaron contra un servidor.

**Versiones (2026-12-22):** con soporte 7.0 (hasta agosto de 2027), 8.0, 8.3 y 9.0. Para empezar, una versión mayor. Las actualizaciones van de mayor en mayor.

## Modelar
Al revés que en lo relacional: parte de las consultas. **Lo que se lee junto se guarda junto.**

| Incrustar | Referenciar |
|---|---|
| Relación uno a pocos, sin vida propia | Crece sin límite |
| Se lee siempre con el padre | Se consulta por sí solo |
| Cambia poco | Se comparte y cambia seguido |

- **Ningún arreglo sin límite.** Máximo 16 MB por documento, y mucho antes ya es lento.
- Patrones: subconjunto (últimas 10 reseñas dentro, el resto fuera), referencia extendida (copia de nombre y foto), cubeta.
- Flexible no es sin esquema. Aplica validación:
```js
db.createCollection("pedidos", { validator: { $jsonSchema: {
  bsonType: "object", required: ["clienteId", "estado", "total", "creadoEn"],
  properties: {
    estado: { enum: ["pendiente", "pagado", "anulado"] },
    total: { bsonType: "decimal" }, creadoEn: { bsonType: "date" } } } } })
```
- Dinero en `Decimal128`; fechas en `Date`, no texto. Campo `schemaVersion` si el formato va a evolucionar.
- Muchas colecciones con `$lookup` encadenados: señal de que el dominio es relacional.

## Índices
- Regla **ESR**: igualdad, orden, rango.
- `explain("executionStats")`: compara `totalDocsExamined` con `nReturned`; `COLLSCAN` y `SORT` en memoria son señales.
- Parciales, TTL, y de varias claves (un solo arreglo por índice compuesto). `$indexStats` para el uso.
- `hideIndex()` antes de borrar.
- `$regex` solo aprovecha el índice si está anclada al inicio y distingue mayúsculas. Expresiones de usuario sin escapar son un riesgo.
- Paginación por `_id` o clave, no `skip` alto.

## Consistencia
- Un documento se modifica de forma atómica: buen modelo, pocas transacciones. Las de varios documentos requieren conjunto de réplicas y cuestan más.
- `w: "majority"` para lo que no se puede perder. Leer de secundarios puede devolver datos viejos.
- `findOneAndUpdate` con condición y operadores (`$inc`), no leer, modificar y guardar.
- Unicidad: índice `unique`. Con `upsert` concurrente también es necesario.

## Telemetría
Colecciones de series temporales, nativas:
```js
db.createCollection("lecturas", {
  timeseries: { timeField: "medidoEn", metaField: "origen", granularity: "seconds" },
  expireAfterSeconds: 60 * 60 * 24 * 90
})
db.lecturas.createIndex({ "origen.dispositivoId": 1, medidoEn: -1 })
db.lecturas.insertMany(lote, { ordered: false })
```
- `metaField`: lo que identifica la fuente y casi no cambia. Nunca una medición ahí: destruye el agrupamiento.
- `granularity` según el intervalo entre lecturas de **una misma fuente**. Después se puede aumentar, no reducir.
- **No garantizan unicidad:** los duplicados se evitan antes, o se resuelven al leer.
- Actualizar y borrar tienen restricciones. No se convierte una colección normal: se crea otra y se copia.
- Resúmenes: agregación con `$dateTrunc` y `$merge` hacia una colección por hora, desde un programador.
- Desde la 8.0 está obsoleto fragmentar por el campo de tiempo: usa el de metadatos.

## Escala y operación
- Producción: tres miembros con datos. Fragmenta solo cuando no quepa: la clave es la decisión más difícil de deshacer. Cardinalidad alta, reparto parejo, presente en las consultas.
- El conjunto de trabajo debe caber en memoria.
- `mongodump` sirve en bases chicas; en grandes, instantáneas o respaldo administrado.
- Perfilador con umbral, no nivel 2 permanente en producción.

## Seguridad
Autenticación **activada** y sin exposición a internet: es la causa clásica de robos de datos. Rol por aplicación. Valida que la entrada sea del tipo esperado: un objeto donde esperabas texto (`{"$ne": null}`) altera la consulta.

## Al auditar
- [ ] Autenticación, red, versión
- [ ] Documentos cerca del límite; arreglos que crecen
- [ ] `COLLSCAN` frecuentes; índices sin uso
- [ ] El mismo campo con distintos tipos
- [ ] `writeConcern` real de lo crítico
- [ ] Telemetría en colecciones comunes
