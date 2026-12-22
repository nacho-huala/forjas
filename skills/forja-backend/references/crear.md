# Modo Crear

Pasos: 1 Requisitos · 2 Amenazas · 3 Diseño (pausa) · 4 Esqueleto · 5 Identidad · 6 Primer flujo completo · 7 Asíncrono y RAG · 8 Preparación · 9 Entrega

## 1. Requisitos
`entrevista.md`. Lo no confirmado se escribe como supuesto.

## 2. Amenazas, en una página
Qué hay de valor, quién querría abusar y por dónde entra. Cinco a diez líneas bastan, y orientan todo lo demás: un sistema con pagos y otro de lectura pública no necesitan lo mismo.

## 3. Diseño (pausa)
- **Módulos** por dominio y sus dependencias.
- **Contratos** de los endpoints principales: ruta, quién puede, entrada, salida, errores, si es idempotente, límite y plazo.
- **Autenticación y autorización**, con una matriz de permisos.
- **Datos:** modelo lógico (con `forja-db` si está).
- **Síncrono o asíncrono**, y por qué.
- **Lo que no se hará todavía.**

Muéstralo con `assets/plantilla-diseno.md` y detente.

## 4. Esqueleto
Con la guía del framework y su pieza base: configuración validada al arrancar, registro estructurado, errores uniformes, identificador de solicitud, límites de tamaño y plazo, salud, cierre ordenado, contenedor, CI con linter, tipos, pruebas y análisis de dependencias. Todo **antes** del primer endpoint: agregarlo después obliga a tocar cada ruta.

Fija versiones con archivo de bloqueo. Comprueba la versión que instala cada comando: `latest` puede ser una candidata.

## 5. Identidad
Autenticación, sesiones, política de autorización y una prueba que recorra **todas** las rutas y falle si alguna no declara su acceso. Límites en login, registro y recuperación desde el primer día.

## 6. Primer flujo completo
Una función real de punta a punta: validación, permiso por objeto, transacción, respuesta, pruebas de éxito y de rechazo, documentación. Es el molde de las siguientes; revísalo con el usuario antes de repetirlo.

## 7. Asíncrono y RAG
Solo si el diseño los pide. `asincronia.md` y `rag.md`.

## 8. Preparación para producción
- [ ] Secretos fuera del código; claves separadas por entorno
- [ ] Rol de base sin permisos de dueño; migraciones como paso propio
- [ ] Límites, plazos y pool coherentes entre proxy, app y base
- [ ] Alertas de errores, latencia, colas y saturación
- [ ] Documentación y panel de administración sin exposición accidental
- [ ] Respaldo restaurado al menos una vez
- [ ] Despliegue y vuelta atrás ensayados
- [ ] `auditar_backend.py` y `probar_api.py` sin fallas sin explicar

## 9. Entrega
Código, plan, README con arranque local en pocos comandos, variables de entorno documentadas (sin valores) y decisiones con sus motivos.
