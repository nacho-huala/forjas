# Modo Crear: base de datos desde cero

Pasos: 1 Requisitos · 2 Accesos · 3 Motor · 4 Modelo (pausa) · 5 Físico · 6 Migraciones · 7 Seguridad y operación · 8 Prueba · 9 Entrega

## 1. Requisitos
Aplica `entrevista.md`. Escribe como supuesto todo lo que el usuario no confirmó.

## 2. Accesos principales
Lista de 5 a 15 operaciones reales antes de dibujar tablas:

| Operación | Filtro y orden | Filas | Frecuencia | Latencia aceptable |
|---|---|---|---|---|
| Últimos pedidos de un cliente | cliente, fecha desc | 20 | alta | 50 ms |

Es la base para elegir índices y particiones, y lo que se prueba al final. En MongoDB y ClickHouse, además, decide la forma misma de los datos.

## 3. Motor y versión
Confirma o recomienda. Elige una versión con soporte por varios años (cada guía de motor indica cuáles) y comprueba que el alojamiento ofrezca las extensiones necesarias **en la edición necesaria**.

## 4. Modelo lógico (pausa)
Con `general/modelado.md`: entidades, relaciones, claves, restricciones, y qué dato es fuente de verdad. Muestra un diagrama entidad-relación (Mermaid sirve) y una tabla con las decisiones discutibles y su alternativa.

Detente aquí. Corregir una relación ahora es una frase; con datos, una migración.

## 5. Diseño físico
Con la guía del motor:
- Tipos exactos, convención de nombres, intercalación y zona horaria.
- Índices: los que exigen las claves y los accesos del paso 2. Cada uno con la operación que lo justifica; los demás esperan a tener evidencia.
- Telemetría: `general/series-temporales.md`. Partición, compresión, agregados y retención se definen **desde el primer día**: particionar después una tabla enorme es costoso.
- Tablas que crecen sin límite (auditoría, eventos, sesiones): define su retención ahora.

## 6. Migraciones
Usa la herramienta del proyecto (Alembic, EF Core, Flyway, Prisma, Liquibase…); si no hay, propón una propia de su ecosistema. Todo el esquema nace de migraciones versionadas, incluidos extensiones, roles, políticas y particiones. Los datos de referencia van en migraciones; los de prueba, aparte.

## 7. Seguridad y operación
Mínimo para salir a producción:
- Rol dueño del esquema distinto del rol de la aplicación (`general/seguridad.md`).
- Respaldo automático y **una restauración probada** (`general/operacion.md`).
- Registro de consultas lentas, alertas de espacio y conexiones.
- Pool de conexiones dimensionado (`general/acceso-desde-la-app.md`).

Ajusta al tamaño real: un prototipo no necesita alta disponibilidad, pero sí respaldo si alguien va a lamentar perder los datos.

## 8. Prueba
En una base del mismo motor y versión: aplica las migraciones desde cero, carga datos sintéticos con volumen y **distribución** creíbles (un cliente grande, muchos chicos), ejecuta los accesos del paso 2 y revisa sus planes. Intenta también insertar datos inválidos. Con telemetría, simula la ingesta al ritmo máximo estimado.

## 9. Entrega
- Migraciones y, si procede, modelos del ORM.
- `audit/db/…_plan-db-design.md` con la plantilla.
- Diccionario de datos breve: propósito de cada tabla, columnas no obvias, unidades. Mejor como comentarios en el esquema (`COMMENT ON` o equivalente), donde no se desactualizan tan fácil.
- Señales que obligarían a revisar el diseño: por ejemplo, "si la ingesta supera 10 veces lo estimado".
