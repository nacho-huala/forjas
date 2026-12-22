# Cambios de esquema sin cortes

## Antes
Pregúntate cuatro cosas: ¿qué **bloqueo** toma y por cuánto? ¿Reescribe la tabla? ¿Funciona con la versión **anterior** de la app, que seguirá viva durante el despliegue? ¿Cómo se vuelve atrás?

El riesgo suele estar en la espera: un cambio instantáneo que aguarda detrás de una consulta larga forma una fila que detiene todo. Pon un tiempo máximo de espera de bloqueo y reintenta.

## Expandir y contraer
Para renombrar, cambiar tipo, dividir o mover columnas, en despliegues separados:
1. **Expandir:** agregar lo nuevo, compatible y sin exigirlo.
2. **Escribir en ambos** lados.
3. **Rellenar** el histórico por lotes.
4. **Verificar** que coinciden, con conteos y comparación.
5. **Leer** de lo nuevo.
6. **Dejar de escribir** lo viejo.
7. **Contraer:** eliminarlo, cuando ya nadie lo use y exista respaldo.

Un `RENAME` es instantáneo en la base y aun así rompe la app anterior.

## Operaciones comunes
| Cambio | Riesgo | Camino seguro |
|---|---|---|
| Columna nullable | Bajo | Directo |
| Columna `NOT NULL` con valor por defecto | Depende del motor y versión | Consultar la guía; si reescribe, en pasos |
| Índice en tabla grande | Bloquea escrituras | Modalidad en línea del motor |
| FK o `CHECK` | Recorre la tabla con bloqueo | Agregar sin validar y validar después, si se puede |
| Cambiar tipo | Suele reescribir | Expandir y contraer |
| Eliminar columna o tabla | Irreversible | Quitar del código primero, esperar, respaldar |
| Dato masivo | Bloqueos, log, réplicas | Por lotes, fuera de la migración de esquema |

## Reglas
- Una migración aplicada en un entorno compartido no se edita: se agrega otra.
- Esquema y relleno masivo van separados.
- Lee el SQL que genera la herramienta. Los autogeneradores confunden renombrar con borrar y crear, y omiten extensiones, particiones, índices parciales y políticas.
- Comprueba que modelos y base real coincidan antes de empezar. Los cambios hechos a mano aparecen aquí.
- La reversión se prueba. Si no es posible sin perder datos, dilo y define el plan: respaldo o corrección hacia adelante.
- Mide la duración en una copia de tamaño real.
- La copia con tabla sombra necesita capturar inserciones, actualizaciones **y** borrados. Prefiere una herramienta madura antes que disparadores propios.

## Cambiar de motor
Inventaría tipos, funciones, colaciones, comportamiento de `NULL` y cadena vacía, secuencias y SQL propio. Migra una copia, compara conteos y sumas por tabla, prueba consultas críticas, y solo entonces planifica el corte: ventana, o replicación con paso final. Conserva el origen en solo lectura hasta confirmar.
