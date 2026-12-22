# Mostrar la base de datos

Un diagrama con todas las tablas de un proyecto grande no explica nada. Se muestra **por partes con sentido de negocio**, hasta 8 tablas cada una, y el resto queda en un buscador.

## 1. Obtener el DBML
Se genera, no se transcribe. Va en `docs/db/esquema.dbml`, con este aviso arriba: `// Generado. No editar: usa grupos.dbml`.

**Mejor camino: desde la base local ya migrada.**
```bash
npx -y @dbml/cli db2dbml postgres "$DATABASE_URL_LECTURA&schemas=ventas,stock" -o docs/db/esquema.dbml
```
- Usa una base local o de pruebas y un usuario de solo lectura. No producción. La URL queda en el historial del shell si la escribes literal: pásala por variable.
- **Nombra siempre los esquemas** (`?schemas=` o `&schemas=`). Con TimescaleDB, sin eso aparecen decenas de tablas internas.
- También acepta `mysql`, `mssql`, `oracle`, `snowflake` y `bigquery`.

**Sin base a mano:** convierte SQL con `npx -y @dbml/cli sql2dbml --postgres archivo.sql -o docs/db/esquema.dbml`.
- SQLAlchemy: `assets/sql_desde_modelos.py` imprime el SQL desde los modelos.
- Prisma 7: `npx prisma migrate diff --from-empty --to-schema prisma/schema.prisma --script`.
- Django: corre las migraciones en una base local y usa `db2dbml`.
- **Evita `pg_dump` como entrada:** `sql2dbml` 13.1.1 convierte `timestamp with time zone` en `timestamp` y pierde las columnas `IDENTITY`. El diagrama mentiría. Lo mismo pasa con cualquier SQL que lo escriba con palabras (Django, SQLAlchemy sin ese script): cámbialo antes por `timestamptz`.

Revisa el resultado contra dos tablas reales. Particiones, políticas RLS y triggers no salen en DBML: van en la nota de la tabla.

## 2. Elegir las partes
```bash
python3 $S/esquema.py docs/db/esquema.dbml
```
Muestra las tablas más conectadas, una agrupación mecánica y las tablas sin nota. La agrupación es un borrador: mira los flujos y agrupa por lo que la gente hace ("Pedidos y pagos"), no por prefijo.

Escribe `docs/db/grupos.dbml` a mano. Sobrevive cuando se regenera el esquema:
```dbml
TableGroup "Mediciones" [note: 'Del sensor en terreno al resumen por hora que muestra el panel.'] {
  red.canales
  red.sensores
  telemetria.lecturas
}
```
- De 3 a 7 grupos. Hasta 8 tablas por grupo, idealmente 4 a 6.
- Una tabla va en un solo grupo. Si otro la necesita, el sitio la dibuja sola como referencia en gris.
- Fuera: migraciones, sesiones, auditoría, catálogos sin lógica. Siguen en el buscador.
- Pocas tablas (hasta 8): un grupo y listo.

## 3. Explicar
Lo que da valor no es la forma sino la nota. Escríbela **en la base** con `COMMENT ON TABLE/COLUMN` (o `comment=` en SQLAlchemy) mediante una migración: `db2dbml` la trae sola y no se pierde. Si no se puede migrar, un archivo aparte no sirve, porque DBML no admite repetir la tabla: anótalo en `docs/flujos/`.

- **Tabla:** qué representa **una fila**. "Una caída de caudal, desde que empieza hasta que se recupera", no "Tabla de alertas".
- **Columna:** solo lo que el nombre no dice: unidad, moneda, zona horaria, estados, quién la escribe.

Proponer comentarios está bien; crear la migración, solo si lo piden.
