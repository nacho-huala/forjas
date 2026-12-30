# Revisar o mudar un despliegue

## Revisar
Solo lectura. Pide capturas o salidas de los paneles si no tienes acceso; no pidas claves.

1. **Qué corre dónde.** Dibuja las piezas y compáralas con `docs/DESPLIEGUE.md` y `mirar_proyecto.py`. Lo que nadie reconoce se anota, no se apaga.
2. **Datos.** ¿Hay respaldo, dónde, de cuándo, y alguien lo restauró? Es lo primero que se arregla.
3. **Puertas abiertas.** Base visible desde internet, paneles sin segundo factor, claves en git, cuentas de gente que ya no está, archivos públicos sin querer.
4. **Vuelta atrás.** ¿Se sabe qué versión corre y cómo volver?
5. **Avisos.** ¿Quién se entera si se cae a las tres de la mañana?
6. **Costo.** Con las últimas tres facturas: qué pesa más, qué está sobrado (menos de 20 % de uso sostenido), qué quedó huérfano (discos, direcciones, ambientes de prueba). Cotiza la alternativa con el script antes de proponer un cambio.
7. **Un solo punto.** ¿Qué pieza o qué persona, si falta, detiene todo? Incluye la cuenta del dominio.

Entrega en `audit/deploy/` un informe y tareas `DEP-xx` ordenadas: datos, puertas abiertas, vuelta atrás, avisos, costo. Cada una con evidencia, riesgo de hacerla y cómo se comprueba. **Pausa** antes de ejecutar.

Bajar el costo no justifica quedar sin respaldo. Si propones un plan menor, di qué se pierde.

## Mudar
1. **¿Vale la pena?** Ahorro mensual × 12 contra las horas de la mudanza y el riesgo. Si no se paga en un año, dilo.
2. **Inventario de lo que ata:** auth, archivos, funciones, tareas programadas, direcciones en correos ya enviados, llamadas entrantes de terceros, listas de IP permitidas.
3. **Levantar lo nuevo en paralelo** y probarlo con una copia de los datos.
4. **Pasar la base:**
   - *Corte corto aceptable:* modo mantención, `pg_dump` y `pg_restore`, comparar conteos y sumas por tabla, cambiar. Ensáyalo antes para saber cuánto tarda.
   - *Sin corte:* replicación lógica y cambio al alcanzar. Las secuencias y lo que no tiene clave primaria no se copian solos: revísalos.
   - *SQLite a PostgreSQL:* `pgloader` o un script propio. SQLite acepta texto en una columna numérica y PostgreSQL no: busca esos casos antes. Los pasos con `forja-db`.
5. **Archivos** con `rclone`, dos pasadas: una con anticipación y otra en el corte.
6. **Cambiar DNS** y dejar lo antiguo encendido y en solo lectura al menos una semana.
7. **Volver** debe ser posible hasta que se escriban datos nuevos en el destino. Desde ahí, volver también es una mudanza: dilo antes de cruzar.
8. Apagar y borrar lo antiguo, con aprobación, después de un respaldo final guardado aparte.
