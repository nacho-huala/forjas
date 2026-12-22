# Documentar un repo que ya existe

Riesgo principal: escribir con seguridad cosas que el código no hace. Avanza de lo comprobable a lo interpretado y deja marcado lo segundo.

## 1. Mapa sin leer todo
```bash
python3 $S/inventario.py . > /tmp/inventario.md
python3 $S/revisar_docs.py .
```
El inventario da tecnologías, comandos, carpetas, archivos que más cambian, rutas, tareas, variables y documentos. Son pistas por patrón: pueden fallar.

Si el repo es mediano o grande, `mapa-del-codigo.md` explica cómo ver qué depende de qué con graphify, si el usuario lo acepta.

## 2. Leer lo que manda
En este orden, y para antes si ya entiendes el sistema:
1. README y documentos vigentes. Anota qué afirman, para contrastarlo.
2. `docker-compose`, Dockerfile, CI: dicen cómo corre **de verdad**.
3. Puntos de entrada y configuración.
4. Modelos o migraciones.
5. Los archivos que más cambian. Ahí están las reglas de negocio y las trampas.
6. `git log --oneline -40` y los mensajes de commits grandes: dan razones que el código no dice.

En un monorepo o un repo grande, acota: propone 3 a 5 zonas y pregunta por cuál partir. Un documento bueno de la zona central vale más que veinte superficiales.

## 3. Seguir dos o tres recorridos completos
Elige los que explican el negocio (crear un pedido, llega una lectura, iniciar sesión). Síguelos por el código de punta a punta, archivo por archivo, y escribe `docs/flujos/<nombre>.md`. Es el paso que más conocimiento saca a la luz: anota lo raro en `DISCOVERIES.md` y lo roto en `BACKLOG.md`.

## 4. Confirmar con la persona
Junta las dudas en una sola tanda de hasta 5 preguntas sobre lo que el código no puede contestar: por qué se eligió algo, qué está abandonado, qué no se debe tocar, qué viene ahora. Mientras tanto sigue; lo no respondido queda `Sin confirmar:`.

## 5. Escribir
Orden: `ARCHITECTURE.md`, `CLAUDE.md`, `README.md`, `memory/`. Los dos del medio son resúmenes del primero, por eso van después.

- **`STATE.md`** sale de los últimos commits, ramas abiertas y lo que diga la persona. No la inventes desde el código.
- **`DECISIONS.md`**: solo decisiones con evidencia (commit, issue, comentario, la persona). Sin motivo conocido: `**Por qué / Trade-off:** motivo no registrado`.
- **`BACKLOG.md`**: los TODO/FIXME del inventario son candidatos. Descarta los resueltos y agrupa los repetidos. No copies los 80.

## 6. Comprobar
Corre los comandos que escribiste. Elige cinco afirmaciones al azar de `ARCHITECTURE.md` y `CLAUDE.md` y busca en el código qué las sostiene; si una cae, revisa todas. Termina con `revisar_docs.py`.
