# Trabajo asíncrono y eventos

Contenido: ¿Hace falta? · Elegir · Entrega · Tareas · Eventos · RabbitMQ · Celery · BullMQ · Valkey · Programadas · Caché

## ¿Hace falta?
Encola lo que tarda, lo que depende de terceros, lo que puede reintentarse y lo que llega en ráfagas. Lo que el usuario necesita en la respuesta, no.

`BackgroundTasks` de FastAPI, un hilo o una promesa sin esperar viven en el proceso: si se reinicia, **se pierden sin aviso**. Solo para lo que no importa perder.

## Elegir
| Necesidad | Opción |
|---|---|
| Ya hay PostgreSQL y volumen moderado | **Cola en la base:** Procrastinate (Python), pg-boss (Node). Encola en la misma transacción y no agrega infraestructura |
| Tareas en Python | **Celery:** maduro y completo. **Dramatiq:** más simple. **Taskiq:** si el código es `async` |
| Tareas en Node | **BullMQ** |
| Enrutar mensajes entre servicios | **RabbitMQ** con colas *quorum*, o **NATS JetStream** |
| Flujo de eventos que varios releen, alto volumen | **Kafka** o Redpanda; Valkey Streams en escala menor |
| Procesos largos de muchos pasos, con esperas y compensaciones | **Temporal** u otro motor de flujos |

**Celery es solo de Python.** `arq` está en mantenimiento: no lo elijas para algo nuevo. Django 6 trae `django.tasks`, que define la interfaz pero **necesita un ejecutor aparte**.

**Valkey en lugar de Redis:** bifurcación bajo la Linux Foundation, con licencia BSD. Redis 8 ofrece AGPLv3 o licencias propias. Mismo protocolo para lo que usan estas guías; revisa si necesitas módulos exclusivos de Redis.

Menos piezas es mejor: no sumes RabbitMQ si Valkey o la base ya cubren el caso.

## Entrega: al menos una vez
"Exactamente una vez" de punta a punta no existe. Todo mensaje puede **repetirse, atrasarse y desordenarse**. Por eso:
- **Consumidor idempotente.** Restricción única, estado condicional (`UPDATE … WHERE estado = 'pendiente'`), o `una_vez()` de `eventos.py`, en la **misma transacción** que el efecto. Con terceros, clave de idempotencia.
- **Confirma después** de completar, no al recibir.
- **Reintentos** con espera creciente y azar, máximo definido, y solo para errores transitorios. Un dato inválido va directo a fallidas.
- **Cola de fallidas** con alerta, dueño y forma de reprocesar. Sin quien la mire, es un basurero.

### El problema de escribir en dos lugares
Guardar en la base y publicar en la cola son dos operaciones: si el proceso muere entre ambas, el pedido existe y nadie se entera, o al revés.

**Outbox:** guarda el evento en una tabla dentro de la misma transacción y publícalo después. Piezas: `esquema.sql`, `eventos.py`. Si el evento solo dispara una tarea propia y perderla es tolerable, basta encolar **después** del commit (`transaction.on_commit` en Django).

## Diseñar tareas
- Pasa **identificadores**, no objetos: al ejecutarse, el estado habrá cambiado.
- Pequeñas y divisibles; una por elemento, no un bucle de una hora.
- Plazo máximo en cada una. Colas separadas por prioridad y duración: un informe no debe frenar los correos.
- Al cambiar los argumentos, compatibilidad con los mensajes **ya encolados**. Durante el despliegue conviven dos versiones.
- Vigila la **antigüedad del mensaje más viejo**, no solo el largo.
- Contrapresión: si la cola crece sin límite, rechaza o degrada en la entrada.
- Guarda en tu base el estado que el usuario consulta.

## Eventos
- Un **comando** pide (`EnviarFactura`, un destinatario); un **evento** informa (`PedidoPagado`, cuantos quieran).
- Contrato: `evento_id`, tipo, versión, instante, organización y datos mínimos. CloudEvents es un buen formato. Solo cambios compatibles; lo demás, otra versión.
- Orden garantizado solo por clave (`pedido_id`), y solo si el broker lo permite. Incluye un número de versión para descartar lo atrasado.
- Varios pasos entre servicios: **saga**, con compensación explícita para cada uno.
- Propaga el identificador de correlación.
- Dentro de un monolito, una llamada directa es más clara que un evento.

## RabbitMQ
Las colas espejadas se eliminaron en la 4.0: usa **quorum**, que admiten 20 reentregas por defecto y luego descartan o derivan el mensaje. Configura siempre su cola de fallidas. Publicación con **confirmación**, mensajes persistentes, `prefetch` acotado, confirmación manual, y una conexión con canales, no una por mensaje. Alarmas de memoria y disco: al activarse, bloquea a quienes publican.

## Celery
Pieza base: `tareas_celery.py`, probada con Valkey y con RabbitMQ.
- `acks_late` con `reject_on_worker_lost` repite lo que un proceso muerto dejó a medias: exige idempotencia. Una tarea que siempre mata al proceso se repetirá sin fin en Redis; en colas quorum la detiene el límite de reentregas.
- Con Redis o Valkey, `visibility_timeout` debe superar la tarea o demora más larga, o se ejecutará dos veces.
- Serialización JSON; nunca `pickle`.
- `soft_time_limit` para limpiar, `time_limit` para matar.
- Colas *quorum*: los reintentos con demora exigen un exchange de tipo `topic`, ya configurado.
- **Un solo** `beat`, y protege igualmente las tareas contra dobles ejecuciones.
- Instala `celery[redis]`, no `celery` y `redis` por separado.
- Celery no ejecuta `async def` de forma natural: o código síncrono, o Taskiq.

## BullMQ
Pieza base: `cola_bullmq.mjs`. Desde la 6 no trae cliente: se le entrega uno y lo cierras tú. Requiere `maxmemory-policy noeviction`; si compartes servidor con la caché, sepáralos. Trabajo de CPU en procesos aparte. `jobId` evita duplicados mientras el trabajo exista.

## Valkey o Redis
Caché, límites, sesiones, bloqueos, colas. No como única copia de algo importante, salvo persistencia configurada y pérdida aceptada. Todo con vencimiento, prefijo y organización. `SCAN`, no `KEYS`. Con contraseña, TLS y sin exposición.

**Bloqueo distribuido:** `SET clave valor NX PX`, liberado solo si el valor coincide. Puede vencer mientras aún trabajas: sirve para evitar trabajo repetido, no para garantizar corrección. Para eso, la base.

## Tareas programadas
Programador único, o que tolere varios. Bloqueo por ejecución, zona horaria explícita, qué hacer si se saltó una, y alerta si **no** corrió.

## Caché
Define vencimiento, quién invalida y cuánto puede estar vieja. Contra la estampida al vencer: azar en el vencimiento y un solo recálculo. La clave incluye organización, usuario y versión. Si la caché cae, ¿aguanta la base?
