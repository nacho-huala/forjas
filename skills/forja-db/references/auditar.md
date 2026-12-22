# Modo Auditar

## Fase 1: Auditoría y plan

### 1. Contexto
Motor, versión, edición, alojamiento, tamaño, y qué duele. Aplica `entrevista.md` sin repetir lo que ya está en el código. Comprueba si la versión sigue con soporte.

### 2. Evidencia, según el acceso disponible

| Acceso | Qué hacer | Qué no se puede afirmar |
|---|---|---|
| Solo código | Leer modelos, migraciones, consultas y configuración | Rendimiento real, índices sin uso, crecimiento |
| El usuario ejecuta y pega | Entregar el script de `scripts/diagnostico/` y las consultas a explicar | Lo que no pegó |
| Conexión de solo lectura | Ejecutar el diagnóstico tú mismo, con límite de tiempo | — |

Los diagnósticos solo leen catálogos y estadísticas. Léelos con el usuario si pregunta. Interpreta con cuidado:
- Las estadísticas se reinician con el servidor. "Índice sin uso" tras dos días no prueba nada; puede servir al cierre de mes. Pide cubrir un ciclo completo del negocio, y revisa también las réplicas.
- Las sugerencias automáticas de índices ignoran el costo de escritura y se repiten entre sí. Son pistas.

### 3. Revisa por frentes

| Frente | Busca | Guía general |
|---|---|---|
| Integridad | Sin PK, FK sin declarar, huérfanos, dinero en flotante, fechas sin zona | `modelado.md` |
| Consultas | Las de mayor tiempo **acumulado**, no solo las más lentas; planes, N+1, `OFFSET` alto | `indices-y-consultas.md` |
| Índices | Faltantes con evidencia, duplicados, sin uso | `indices-y-consultas.md` |
| Volumen temporal | Tablas de eventos sin partición ni retención | `series-temporales.md` |
| Concurrencia | Transacciones largas, bloqueos, deadlocks | `transacciones-y-concurrencia.md` |
| Acceso | Pool, transacciones, cargas fila a fila | `acceso-desde-la-app.md` |
| Migraciones | Diferencias entre modelos y base real, cambios que bloquean | `migraciones.md` |
| Seguridad | App con permisos de dueño, secretos, SQL concatenado | `seguridad.md` |
| Operación | Respaldo sin probar, versión sin soporte, espacio | `operacion.md` |

Usa además la lista "Al auditar" de la guía del motor.

### 4. Clasifica

- **Crítico:** pérdida o corrupción de datos, exposición, caída probable, versión sin soporte y expuesta.
- **Alto:** degrada operaciones importantes hoy, o lo hará en meses al ritmo actual.
- **Medio:** costo o riesgo acotado.
- **Bajo:** higiene.

Anota además **riesgo del cambio**, **certeza** (medido, visible en el código o hipótesis) y **nivel de solución**:

| Nivel | Solución |
|---|---|
| N1 | Consulta, índice o estadísticas |
| N2 | Patrón de acceso: transacciones, pool, lotes, N+1 |
| N3 | Esquema, tipos, partición, retención |
| N4 | Preagregados y vistas materializadas |
| N5 | Caché, réplicas de lectura |
| N6 | Lógica en la base u otro motor |

Prefiere el nivel más bajo que resuelva. Primero lo crítico; después, alto impacto con riesgo bajo.

### 5. Escribe el plan
Con `assets/plantilla-auditoria.md`; sincroniza `ACTIVE_PLAN.md`. Cada `DB-xx` se aplica y revierte solo. Incluye lo que está **bien** y conviene no tocar: evita que alguien lo "arregle" después.

En el chat: diagnóstico en pocas líneas, los tres ítems principales, lo que no pudiste verificar y por cuál empezar. Detente.

## Fase 2: Un ID a la vez

1. Lee solo ese ítem y sus archivos. Comprueba que siga vigente: el esquema pudo cambiar.
2. **Mide antes:** plan, tiempo y tamaño, en `benchmarks/DB-XX_benchmark.md`.
3. Prepara el cambio con `general/migraciones.md` y la guía del motor: migración, bloqueo esperado, duración estimada, reversión.
4. Aplícalo en un entorno de prueba.
5. **Mide después** en las mismas condiciones. Repite varias veces: la primera ejecución lee de disco. Si no mejoró, dilo y revierte; un índice inútil es una carga.
6. Actualiza el estado y entrega: qué cambió, cómo desplegarlo, cómo comprobarlo en producción, cómo revertirlo y el siguiente ID.
