# Memoria del proyecto

Vive en el repo y en git: la ve todo el equipo y cualquier agente, y no depende de herramientas externas. La memoria automática de Claude Code, u otras como claude-mem, puede convivir, pero es de cada equipo o persona: lo que importe al proyecto se escribe aquí.

## Checkpoint
Al cerrar un módulo, un refactor o una depuración, o cuando lo pidan:

1. Mira qué cambió: `python3 $S/falta_documentar.py .` dice qué documentos quedaron atrás. Complétalo con `git status --short`, `git diff --stat`, `git log --since=<fecha de STATE.md> --oneline`, y lo conversado.
2. **`STATE.md`**: pasa lo terminado a *Completado recientemente* (últimos 10; el resto se borra, git lo recuerda), actualiza *Foco actual*, *Próximo paso inmediato* y la fecha. El próximo paso debe permitir retomar sin preguntar: archivo, acción y cómo saber que quedó.
3. **`DISCOVERIES.md`**: agrega lo que costó descubrir y volvería a costar. Con causa y consecuencia, no solo el síntoma.
4. **`BACKLOG.md`**: agrega pendientes y **borra los hechos**; su hito ya está en `STATE.md`. Si un hallazgo ya no aplica, quítalo también.
5. **`DECISIONS.md`**: solo si otro agente podría revertir la decisión por error.
6. **`CLAUDE.md`, `ARCHITECTURE.md`, `docs/db/`, `docs/flujos/`**: solo la línea o el diagrama que el cambio dejó falso.
7. `revisar_docs.py`, y si existe `docs/sitio/`, regenera.
8. Responde con 3 a 5 líneas: qué anotaste y dónde.

No marques como completado algo que no viste funcionar: va a *Foco actual* con "falta comprobar X".

## Formatos
Mantén esta forma, el sitio y el revisor la leen. Plantillas en `assets/plantillas/`.

```markdown
- `[2026-12-15]` **[Base de datos]** (`backend/app/repositories/lecturas.py`): Convertir la fecha con `::date` anula la exclusión de chunks. Filtra por rango sobre `medido_en`.
- [ ] `[2026-12-19]` **[Alertas]** (`backend/app/alertas.py`): Dos trabajadores pueden abrir la misma alerta.
```

## ¿Dónde va?

| Lo que tienes | Archivo |
|---|---|
| Hay que hacer algo | `BACKLOG.md` |
| Hay que saberlo para no tropezar | `DISCOVERIES.md` |
| Se eligió entre alternativas | `DECISIONS.md` |
| Regla que se aplica siempre | `CLAUDE.md` |
| Ítem de una auditoría en curso | su `audit/<área>/ACTIVE_PLAN.md` |

Un hallazgo que se repite tres veces deja de ser hallazgo: súbelo a regla en `CLAUDE.md`, o mejor, a un test o una regla del linter.

## Cuando crece
- `DISCOVERIES.md` sobre 200 líneas: agrupa por módulo con `##` y mueve lo resuelto a `memory/archivo/YYYY.md`. Lo de una sola carpeta puede vivir en el `CLAUDE.md` de esa carpeta.
- Backlog con más de 10 en Alta: pregunta cuáles lo son. Si todo es urgente, la lista no ordena nada.
- Varias personas a la vez: agrega entradas al inicio de la sección, y en ramas largas actualiza `STATE.md` recién al integrar. Es el archivo que más choca.
- Si el equipo ya usa issues, el backlog vive ahí y `BACKLOG.md` guarda solo un enlace y la deuda técnica sin ticket.
