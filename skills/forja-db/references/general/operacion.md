# Operación

## Respaldos
- Parte del negocio: **RPO** (cuánto se puede perder) y **RTO** (cuánto puede tardar en volver).

| RPO aceptable | Mecanismo |
|---|---|
| Un día | Respaldo completo diario |
| Minutos | Completo más log continuo, para recuperar a un punto en el tiempo |
| Casi cero | Réplica síncrona, **además** del respaldo |

- **Un respaldo no probado es una suposición.** Restaura con periodicidad, cronometra y compara con el RTO.
- Una réplica no es un respaldo: copia el `DELETE` accidental en milisegundos.
- Tres copias, dos medios, una fuera del sitio, y al menos una inmutable frente a ransomware.
- Un volcado lógico es cómodo y portátil, pero lento de restaurar en bases grandes; ahí conviene el físico.
- Incluye roles, extensiones, configuración, tareas programadas y claves de cifrado. Sin la clave, el respaldo cifrado no sirve.
- En servicios administrados comprueba retención, región, y qué pasa con los respaldos si se elimina la instancia.

## Monitoreo
Mínimo, con alerta:

| Qué | Por qué |
|---|---|
| Espacio libre y **días hasta llenarse** | Es la caída más evitable |
| Conexiones frente al máximo | Agotarlas detiene todo |
| Latencia p95 y consultas por tiempo total | Lo que siente el usuario |
| Bloqueos y transacciones largas | Causa oculta frecuente |
| Retraso de réplicas | Lecturas viejas; riesgo al conmutar |
| **Edad del último respaldo bueno** | Falla en silencio |
| Tareas de partición y retención | Fallan en silencio, semanas |

Guarda una línea base de un período normal: sin ella no se sabe qué cambió.

## Capacidad
Proyecta por tabla con datos reales de crecimiento. Las palancas, en orden: retención, compresión, índices sobrantes, tipos, y después más hardware. Reserva espacio para reconstruir la tabla mayor.

## Alta disponibilidad
Solo si el RTO lo exige; agrega fallas propias. Define quién decide la conmutación, cómo se entera la app y cómo se evita que dos nodos acepten escrituras. Ensáyala. Las lecturas en réplicas pueden no ver lo recién escrito.

## Mantenimiento
Estadísticas, limpieza e integridad según el motor. Aplica parches menores con regularidad, y planifica la versión mayor antes del fin de soporte: probar en una copia, revisar cambios incompatibles, comparar planes de las consultas principales y tener vuelta atrás.

## Lógica en la base
Restricciones, siempre. Vistas, para dar una interfaz estable. Disparadores, solo para auditoría o invariantes que no se expresen de otra forma: son invisibles para quien lee la app. Procedimientos, cuando evitan muchos viajes o encapsulan permisos. Todo versionado con las migraciones y probado.
