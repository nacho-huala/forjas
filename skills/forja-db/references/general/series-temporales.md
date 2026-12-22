# Telemetría y series temporales

Datos que se agregan sin parar, casi no se modifican, se consultan por rangos de tiempo y pierden valor con la edad. Un diseño transaccional común funciona al principio y falla por volumen: índices que no caben en memoria y borrados que nunca terminan.

## 1. Calcula primero
```bash
python3 <skill>/scripts/estimar_telemetria.py --fuentes 500 --intervalo-s 10 --metricas 8 --retencion-dias 365
```

Orientación, no límites: dependen de hardware, índices y ancho de fila.

| Ingesta sostenida | Total retenido | Enfoque razonable |
|---|---|---|
| < 100 filas/s | < 50 millones | Tabla normal, índice (fuente, tiempo), borrado por lotes |
| < 5.000 filas/s | hasta miles de millones | Partición por tiempo, lotes, preagregados, compresión |
| > 5.000 filas/s, o años de crudo analizados a menudo | más | Extensión especializada o motor columnar; prueba de carga obligatoria |

## 2. Qué ofrece cada motor

| Motor | Partición | Compresión columnar | Agregados continuos | Retención |
|---|---|---|---|---|
| **PostgreSQL solo** | Nativa; automatizar con `pg_partman` | No | Tabla resumen + `pg_cron` o tarea externa | Eliminar particiones |
| **PostgreSQL + TimescaleDB** | Automática | Sí * | Sí * | Política * |
| **SQL Server** | Función y esquema de partición | Índice columnstore | Tabla resumen + SQL Agent (no en Express); vista indexada, con límites | `TRUNCATE … WITH (PARTITIONS)` |
| **MySQL / MariaDB** | `RANGE`; crear y borrar con eventos | No en InnoDB; MariaDB ofrece ColumnStore aparte | Tabla resumen + `EVENT` | `DROP PARTITION` |
| **SQLite** | No; un archivo por período | No | Tabla resumen desde la app | Borrar por lotes o por archivo |
| **MongoDB** | Colecciones de series temporales | Sí | `$merge` programado | `expireAfterSeconds` |
| **Oracle** | Por intervalo, automática (opción con licencia) | Según edición | Vista materializada | `DROP PARTITION` |
| **ClickHouse** | `PARTITION BY` mensual | Nativa | Vista materializada incremental | `TTL` |

\* **TimescaleDB no viene con PostgreSQL.** Es una extensión aparte que se instala y se precarga. Lo marcado requiere su edición Community; varios servicios administrados solo ofrecen la Apache 2, o ninguna. Ver `motores/timescaledb.md`.

Donde el motor no trae la pieza, se construye: partición creada por adelantado, tarea de resumen idempotente, borrado de particiones y una alerta si algo de eso deja de correr. La guía de cada motor tiene la receta.

## 3. Modelo

**Fuentes aparte.** Tabla `dispositivos` con nombre, ubicación y unidades; las lecturas solo llevan su ID. Un texto repetido en mil millones de filas es lo que llena el disco.

**Ancha o angosta:**

| | Ancha: una columna por métrica | Angosta: `(tiempo, fuente, métrica, valor)` |
|---|---|---|
| Conviene si | Las métricas son fijas y llegan juntas | Cambian, son dispersas o muy distintas entre equipos |
| A favor | Menos filas; tipos propios; correlación simple | Métrica nueva sin migrar |
| En contra | Columnas nuevas; muchos nulos si es dispersa | Muchas más filas; pivotar para comparar |

Intermedio útil: una tabla ancha por tipo de equipo. Deja JSON para metadatos ocasionales, no para valores que se grafican.

**Dos tiempos:** `medido_en` (reloj del equipo) y `recibido_en` (servidor), siempre en UTC. Permiten detectar relojes desfasados y datos tardíos. Particiona por `medido_en`, y valida valores absurdos en la entrada: un equipo en 1970 o 2099 crea particiones basura.

**Duplicados:** los equipos reintentan. Clave única `(fuente, medido_en)`, más métrica si es angosta, e inserción que ignore o actualice.

**Calidad:** distingue "sin dato", "cero" y "fuera de rango". Una columna de calidad evita borrar evidencia.

## 4. Escritura
- **Lotes**, no fila a fila: de cientos a decenas de miles de filas, o cada 1–5 s. Usa la carga masiva del motor.
- Si perder datos importa o llegan ráfagas, coloca una cola o un búfer durable (MQTT con persistencia, Kafka, archivo local) entre equipos y base. La base estará caída algún día.
- Ingesta idempotente, para poder reintentar un lote completo.
- Pocos índices: casi siempre basta (fuente, tiempo).
- Lo tardío que cae en una partición comprimida cuesta más. Comprime después de la ventana normal de retraso.

## 5. Lectura
- **Filtra siempre por tiempo**, con límites que el planificador pueda usar. Sin eso se recorren todas las particiones.
- **Reduce antes de graficar:** una pantalla muestra unos miles de puntos. Agrega por intervalo según el rango pedido, y conserva mínimo y máximo para no borrar picos. LTTB sirve para preservar la forma.
- **Último valor por fuente:** tabla `ultimo_valor` actualizada en la ingesta; no busques el máximo del historial en cada carga.
- **Preagregados en escalera:** 1 min → 1 h → 1 día. Guarda suma, conteo, mínimo y máximo: el promedio de promedios es incorrecto si los conteos difieren. Los percentiles tampoco se combinan; usa sketches o recalcula desde el crudo.
- Al agrupar por día, usa la zona horaria del negocio y recuerda los días de 23 y 25 horas.

## 6. Ciclo de vida
Escribe la política: *crudo 90 días → minutos 2 años → horas indefinido*. Elimina **particiones completas**; un `DELETE` de millones de filas bloquea, llena el log y no siempre libera espacio. Antes de eliminar, verifica que el agregado cubra ese período y si hay obligación legal de conservar. Archiva en Parquet si puede volver a necesitarse.

## 7. Tamaño de partición
Que la partición activa, con sus índices, quepa holgadamente en memoria, y que el total quede entre decenas y pocos cientos. Hora: ingesta muy alta. Día: alta. Semana o mes: moderada. Miles de particiones encarecen la planificación. El borrado manda: no puedes retener 7 días con particiones mensuales.

## Al auditar
- [ ] ¿Se borra con `DELETE`? ¿Funciona todavía?
- [ ] ¿Existe la partición del mes próximo? ¿Quién la crea, y qué pasa si falla?
- [ ] ¿Las consultas excluyen particiones? Míralo en el plan.
- [ ] ¿Los tableros leen crudo para rangos largos?
- [ ] ¿Se inserta fila a fila, con un commit por fila?
- [ ] ¿Hay índices que nadie usa sobre la tabla de ingesta?
- [ ] ¿Qué ocurre con duplicados, atrasos y relojes malos?
