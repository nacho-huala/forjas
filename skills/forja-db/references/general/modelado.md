# Modelado

## Forma
- **Normaliza primero** (3FN): cada hecho en un solo lugar. Desnormaliza después, con una lectura medida que lo justifique y un mecanismo definido que mantenga la copia al día.
- Una tabla, un concepto. Muchas columnas nulas que dependen de un `tipo` suelen indicar dos entidades.
- Relación muchos a muchos: tabla intermedia con clave compuesta y sus propios atributos.
- **Copia intencional no es redundancia:** el precio dentro de la línea de pedido es un hecho histórico, no una duplicación del catálogo.
- Evita Entidad-Atributo-Valor para el dominio. Para atributos realmente variables usa una columna JSON y promueve a columna lo que se filtra, une o valida.
- Evita referencias polimórficas (`tipo` + `id` sin FK): la base no puede protegerlas. Alternativas: una FK por tipo con un `CHECK` de exactamente una, o una tabla padre común.

## Claves
- Toda tabla transaccional tiene clave primaria. En telemetría puede ser compuesta (fuente, tiempo) o no existir, si los duplicados se aceptan y está escrito.
- **Entero autoincremental de 64 bits** por defecto. 32 bits se agotan en 2.147 millones, contando también los números perdidos.
- **UUID** cuando los ID se generan fuera, se fusionan bases o no deben ser adivinables en secuencia. Prefiere v7, ordenado en el tiempo. Los v4 dispersan las inserciones, y duele más donde la tabla se ordena físicamente por la PK (InnoDB, SQL Server). Un v7 revela la hora de creación.
- Un ID difícil de adivinar no sustituye a la autorización.
- La clave natural (RUT, correo, código) va con `UNIQUE`, rara vez como PK: cambia o llega mal.
- Declara las claves foráneas con su `ON DELETE` pensado. `CASCADE` solo en partes sin vida propia. Indexa la columna que referencia, salvo prueba en contra; varios motores no lo hacen solos.

## Tipos
| Dato | Usar | Evitar |
|---|---|---|
| Dinero | Decimal exacto o entero en la unidad mínima, más el código de moneda | Flotante |
| Instante | Tipo con zona o UTC explícito | Hora local sin zona |
| Fecha civil (cumpleaños, vencimiento) | `DATE` | Timestamp |
| Evento futuro en hora local | Hora local + zona IANA | Solo UTC: las reglas de horario cambian |
| Medición física | Flotante de precisión adecuada, unidad en nombre o metadatos | Texto |
| Sí/No | Booleano `NOT NULL` | Texto, `NULL` como tercer valor accidental |
| Estado | Texto con `CHECK` o tabla de referencia | Números mágicos |
| Teléfono, documento, código postal | Texto | Número: pierde ceros |
| Archivo | Almacenamiento de objetos + ruta, tamaño y hash | Binarios grandes en la tabla |

Usa el tipo más pequeño que sea **seguro**, no el más pequeño posible.

## Restricciones
- `NOT NULL` salvo que la ausencia signifique algo. Escribe qué.
- `UNIQUE` para reglas de unicidad: comprobar en la app y luego insertar falla con dos peticiones simultáneas.
- `CHECK` para rangos y coherencia (`fin > inicio`).
- Unicidad con `NULL` y comparación de mayúsculas dependen del motor: mira su guía.

## Patrones
- **Borrado lógico:** solo si alguien necesita recuperar. Obliga a filtrar en todas partes y complica la unicidad (índice único parcial donde exista). Con datos personales, no cumple por sí solo una solicitud de eliminación. A menudo una tabla de archivo es mejor.
- **Historial:** tablas temporales del motor si las hay; si no, tabla de auditoría con quién, cuándo, antes y después. Define su retención.
- **Multiinquilino:** columna `tenant_id` en todas las tablas (lo más simple; refuérzalo con seguridad por filas), un esquema por cliente (decenas), o una base por cliente (aislamiento fuerte, más operación). Con columna, encabeza las claves e índices y va en las FK compuestas, para que una fila no apunte a otro cliente.
- **Jerarquías:** lista de adyacencia con CTE recursiva por defecto; ruta materializada o tabla de cierre si se leen subárboles grandes sin parar.
- **`created_at` y `updated_at`** donde sirvan para operar o sincronizar, puestos por la base.

## Nombres
Una convención en todo el esquema, sin palabras reservadas ni necesidad de comillas. FK como `cliente_id`. Unidades en el nombre cuando haya duda: `temperatura_c`, `duracion_ms`. Nombra las restricciones, para que los errores y las migraciones sean legibles.
