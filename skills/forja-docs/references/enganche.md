# Que todo cambio quede documentado

Una skill actúa cuando se la llama. Para que documentar no dependa de acordarse, hay tres seguros, de menos a más estricto. Propón los dos primeros; el tercero, si el equipo lo quiere.

## 1. Cierre de cada forja (siempre)
Toda forja termina así, también si se llamó sola:

1. Actualiza su plan en `audit/<área>/`.
2. Deja en los documentos lo que ella sabe mejor:

   | Forja | Documenta |
   |---|---|
   | `forja-db` | `docs/db/esquema.dbml` regenerado, `grupos.dbml`, decisión de motor o modelo |
   | `forja-backend` | `docs/ARCHITECTURE.md`, `docs/flujos/`, decisión de autenticación o colas |
   | `forja-ui-ux` | `DESIGN.md`, README del sistema, `docs/sitio.json` si cambió un token |

3. Corre `falta_documentar.py` y hace el checkpoint de `memoria.md`.

Si `forja-docs` no está instalada, la forja escribe igual una entrada en `memory/STATE.md` con fecha, qué cambió y qué sigue.

## 2. La regla en el repo (recomendado)
Una línea en `CLAUDE.md` o `AGENTS.md`, para que valga en cualquier conversación, incluso sin skills:
```markdown
Al terminar un cambio: actualiza el documento que lo describe y `memory/STATE.md`. Con forja-docs: "haz un checkpoint".
```

## 3. Aviso automático (opcional, con permiso)
Un *hook* de Claude Code que revisa al terminar cada turno. Se ejecuta fuera de la aprobación habitual de comandos: explícalo y espera un sí.

1. Copia `scripts/` y `assets/` de esta skill a `tools/forja-docs/` del repo.
2. En `.claude/settings.json`, sumándolo a lo que ya exista:
   ```json
   {
     "hooks": {
       "Stop": [
         { "hooks": [ { "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/tools/forja-docs/scripts/falta_documentar.py\" --hook" } ] }
       ]
     }
   }
   ```
Avisa **una vez** por conjunto de pendientes y calla si solo falta `STATE.md` con pocos cambios. En Windows usa `python` en vez de `python3`.

Para el equipo entero, incluida la gente que no usa Claude, ponlo en CI sobre cada pull request, como advertencia y no como bloqueo:
```bash
python3 tools/forja-docs/scripts/falta_documentar.py . --desde origin/main
python3 tools/forja-docs/scripts/revisar_docs.py . --ci
```

## Qué no hacer
- No documentes cada commit. Un cambio que no altera cómo funciona, se usa o se levanta el sistema no necesita más que su mensaje de git.
- No dejes la documentación para el final del proyecto. Al cierre de cada ítem se recuerda el porqué; un mes después, no.
