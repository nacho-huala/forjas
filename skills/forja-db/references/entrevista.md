# Entrevista

Sirve para decidir, no para llenar un formulario. Omite lo que el proyecto ya responde. Haz una primera ronda de hasta cuatro preguntas y otra solo si las respuestas la exigen. Si hay una herramienta de preguntas con opciones, úsala. Ofrece siempre "no sé, recomiéndame".

## Ronda 1: lo que cambia todo

1. **Motor.** ¿Cuál usarás: PostgreSQL, SQL Server, MySQL/MariaDB, SQLite, MongoDB, Oracle, otro, o prefieres una recomendación?
2. **Tipo de datos.** Puede ser más de uno:
   - Transaccional: usuarios, ventas, inventario.
   - **Telemetría o sensores de alta frecuencia**, métricas, eventos, logs.
   - Analítica y reportes sobre mucho histórico.
   - Documentos de estructura variable.
   - Geográficos, texto para buscar, vectores para IA.
3. **Dónde vivirá.** Servidor propio, contenedor, o servicio administrado (cuál). Decide qué extensiones se pueden usar.
4. **Tamaño.** Filas o GB hoy y en dos años, usuarios simultáneos. Un orden de magnitud basta.

## Ronda 2: según lo respondido

**Si hay telemetría** (ver `general/series-temporales.md`):
- Cuántas fuentes, cada cuánto envían y cuántas mediciones trae cada envío.
- ¿Las métricas son fijas o cambian por tipo de equipo?
- ¿Llegan datos tarde, repetidos o corregidos?
- Cuánto tiempo se guarda el dato crudo, y cuánto los promedios.
- Qué se consulta: último valor, últimas 24 horas, tendencias de años. ¿Con qué demora aceptable?

Con eso calcula: `python3 <skill>/scripts/estimar_telemetria.py --fuentes 500 --intervalo-s 10 --metricas 8 --retencion-dias 365`. El número cambia la conversación: muchos casos "de alta frecuencia" caben sin nada especial.

**Si hay dinero, salud o datos personales:** qué normas aplican, quién puede ver qué, si se exige historial de cambios.

**Si es un producto para varios clientes:** ¿qué aislamiento se necesita entre ellos?

**Si va a producción:** cuántos datos se pueden perder (RPO) y cuánto puede estar caído (RTO). Definen respaldos y réplicas.

**Siempre útil:** edición y licencia del motor, quién la va a administrar, y qué conoce el equipo.

**Al auditar, además:** ¿qué duele hoy, desde cuándo y qué cambió? ¿Qué acceso puedo tener: solo código, estadísticas, réplica? ¿Hay ventana de mantenimiento?

## Recomendar un motor

Usa el que el proyecto o el equipo ya domina, salvo que haya una razón concreta en contra. Operar bien un motor vale más que una ventaja marginal de otro.

| Situación | Punto de partida | Cambiar si… |
|---|---|---|
| App web o API general, sin restricciones | PostgreSQL | El equipo ya opera otro bien |
| Ecosistema Microsoft, licencias existentes | SQL Server o Azure SQL | El costo de licencia pesa más |
| Hosting o producto que exige MySQL | MySQL o MariaDB | — |
| App local, móvil, de escritorio, prototipo de un proceso | SQLite | Hay varias máquinas escribiendo |
| Agregados autocontenidos de estructura muy variable | MongoDB, o PostgreSQL con `jsonb` | Predominan relaciones y reportes cruzados |
| Telemetría junto a datos relacionales | PostgreSQL con TimescaleDB | El proveedor no permite la edición necesaria |
| Telemetría o analítica masiva, con pocas actualizaciones | ClickHouse junto a una base transaccional | El volumen real cabe en la base que ya existe |
| Organización con Oracle | Oracle | — |

Presenta una recomendación con su razón principal, la alternativa más seria y qué haría cambiar la decisión. Dos motores son dos respaldos, dos monitoreos y una sincronización: justifica el segundo con números.

Si el usuario ya eligió, respeta la elección. Señala un problema solo si es serio, una vez y con alternativa.
