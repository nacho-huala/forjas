# Iniciar un proyecto

En un proyecto nuevo casi no hay nada que describir. Documenta decisiones e intención; el resto llega con el código.

1. Pregunta, si no está dicho: qué problema resuelve y para quién, tecnologías ya decididas, quién leerá la documentación.
2. Crea `README.md` (`references/readme.md`), `CLAUDE.md` y `memory/STATE.md` con las plantillas de `assets/plantillas/`.
3. Registra en `docs/DECISIONS.md` las elecciones ya tomadas que alguien podría revertir: base de datos, framework, autenticación. Una por cada una, con la alternativa descartada.
4. `docs/ARCHITECTURE.md` cuando existan dos piezas que se hablen. Antes, tres líneas en `CLAUDE.md` bastan. Si describes algo planeado, dilo: "Planeado, sin construir".
5. `BACKLOG.md` y `DISCOVERIES.md` nacen con la primera entrada.

## CLAUDE.md o AGENTS.md

- **Solo Claude:** `CLAUDE.md`.
- **También Codex, Cursor u otros:** el contenido va en `AGENTS.md`, y `CLAUDE.md` contiene la línea `@AGENTS.md` más lo exclusivo de Claude. Si existen ambos y `CLAUDE.md` no importa al otro, Claude Code lee por defecto solo `CLAUDE.md`. Desde la 2.1.277 lee `AGENTS.md` directo cuando no hay `CLAUDE.md`. Fuente: https://code.claude.com/docs/en/memory
- **Reglas de una zona:** `CLAUDE.md` dentro de la carpeta, o `.claude/rules/tema.md` con `paths:` en la cabecera. Ambos cargan solo al trabajar ahí.
- **Procedimientos de varios pasos:** una skill, no `CLAUDE.md`.
- `CLAUDE.md` es contexto, no un candado. Lo que nunca debe pasar se impide con permisos, hooks o CI.

### Qué entra
Comandos exactos (levantar, probar, un solo test, revisar, migrar), una línea por carpeta que importe, reglas que un agente rompería sin saberlas, y punteros a `docs/`, `memory/` y `audit/`.

### Qué no entra
Lo que ya obliga el linter, consejos genéricos ("escribe código limpio"), la lista completa de archivos, historia, ni nada que cambie cada semana. Prueba por línea: si la quito, ¿un agente se equivocaría? Si no, fuera.
