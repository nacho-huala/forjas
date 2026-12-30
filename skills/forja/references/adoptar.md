# Adoptar un repo existente

El sistema ya funciona para alguien. Entender primero, ordenar después, y nunca todo a la vez.

La adopción se gobierna con un **programa**: `audit/forja/ACTIVE_PLAN.md`, creado desde `assets/PROGRAMA_ADOPCION.md`. Dice qué forja va en cada paso, en qué modo, qué entrega y cómo se sabe que terminó. Existe **desde la primera sesión**, para que cualquier chat nuevo pueda seguir con "sigamos con el proyecto".

## Sesión 1: entender y programar

1. **Crea el programa** con lo que ya se sabe: FJ-01 (la foto) y el resto como borrador. Así, si la sesión se corta, hay dónde retomar.
2. **FJ-01 Foto — `forja-docs`, modo Documentar lo existente.** Inventario, arquitectura, 2 o 3 recorridos reales, `CLAUDE.md`, memoria. Nada de cambios de código. Deja `docs/BRIEF.md` con lo que el proyecto **es** hoy, y marca `Sin confirmar` lo deducido. Si el repo pasa de unos 150 archivos de código, ofrece aquí, una sola vez, el mapa con graphify (`references/mapa-del-codigo.md` de `forja-docs`).
3. **Preguntas, una tanda:** qué duele hoy, qué no se puede tocar, qué viene pronto, si hay entorno de pruebas y cuánto tiempo se le quiere dedicar.
4. **Completa el programa** con las reglas de abajo. **Pausa:** muéstralo como tabla corta (paso, forja, qué se obtiene) con lo que saltaste y por qué. Espera el visto bueno.
5. Cierra la sesión: FJ-01 al día, checkpoint y cuál es el paso siguiente.

## Cómo armar el programa

Incluye un paso solo si la foto o las respuestas lo justifican. Escribe la razón en el paso.

| Señal en el proyecto | Paso | Modo |
|---|---|---|
| Hay base de datos y duele, crece o no se sabe si los respaldos sirven | `forja-db` | Auditar |
| Hay API, login, datos de personas, claves o tareas en segundo plano | `forja-backend` | Auditar |
| Pantallas inconsistentes, difíciles de usar o sin sistema | `forja-ui-ux` | Pulir; Forjar si no hay sistema |
| Está en producción o va a estarlo, el costo sorprende, o nadie sabe volver atrás | `forja-deploy` | Revisar o Evaluar |
| Viene una funcionalidad que cruza capas | `forja` | Cambio, al final |

**Orden:** primero lo que puede hacer daño (credenciales, permisos, respaldos), luego lo que frena, luego lo que se ve. Lo que no duele ni se va a tocar no se audita: tres auditorías a la vez producen sesenta tareas y ninguna mejora.

**Un paso cabe en un chat.** Si no cabe, se parte. Las auditorías son de solo lectura.

**No inventes arreglos antes de auditar.** El programa inicial llega hasta "unir los hallazgos". Los pasos de arreglo se agregan ahí, con evidencia.

## Sesiones siguientes

- **Auditorías:** una por chat, con la forja del paso. Cada una deja su plan en `audit/<área>/` y el paso queda `[x]` con el enlace.
- **Unir los hallazgos:** junta los ítems altos de todas las áreas, ordénalos por daño y luego por costo, agrupa los que tocan los mismos archivos, y agrega un `FJ-xx` por grupo. Si dos se contradicen, resuélvelo con el usuario. **Pausa:** aprueba el orden y lo que queda fuera.
- **Arreglos:** de a uno, con el cierre completo de `SKILL.md`.
- **El programa se corrige.** Si un paso muestra que otro sobra o falta, cámbialo, anótalo en *Cambios al programa* y dilo.

Si el usuario pidió avanzar sin pausas, sigue de paso en paso en el mismo chat con las opciones recomendadas, y registra cada una como tomada por ti. Borrar datos, tocar producción, pagar o publicar siempre espera su sí. Si la conversación ya es larga, cierra el paso y sugiere un chat nuevo.

## Lo que no hay que hacer

Lo que encuentres y no entre queda en `memory/BACKLOG.md`. Un repo adoptado no tiene que quedar perfecto: tiene que quedar entendible, seguro y mejor que ayer.

Si ya tenía su propia organización de documentos o decisiones, se respeta. No conviertas todo al formato de las forjas por uniformidad.
