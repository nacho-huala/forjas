# Forjas

Seis skills en español para que Claude diseñe, construya, audite, documente y despliegue proyectos web. Tú describes el problema; cada skill sabe qué preguntar, qué revisar y qué dejar escrito.

| Skill | Sabe de |
|---|---|
| [`forja`](skills/forja/SKILL.md) | Dirigir el proyecto completo: decide el orden y llama a las demás |
| [`forja-docs`](skills/forja-docs/SKILL.md) | README, memoria, decisiones, flujos y un sitio HTML para personas |
| [`forja-db`](skills/forja-db/SKILL.md) | Motor, modelo, índices, migraciones y telemetría en nueve motores |
| [`forja-backend`](skills/forja-backend/SKILL.md) | APIs en Python o JavaScript: acceso, permisos, colas, RAG |
| [`forja-ui-ux`](skills/forja-ui-ux/SKILL.md) | Sistemas de diseño, tipografía, usabilidad, animación y gráficos. Elige qué librerías, skills y MCP usar entre 63 |
| [`forja-deploy`](skills/forja-deploy/SKILL.md) | Dónde desplegar cada capa y cuánto cuesta en CLP y USD; salida a producción con vuelta atrás |

## Instalar

**Claude Code.** Dentro de una sesión:

```text
/plugin marketplace add nacho-huala/forjas
/plugin install forjas@nacho-huala
```

**App de Claude.** Descarga los seis archivos de [`descargas/`](descargas) y agrégalos como skills, si tu cuenta u organización lo permite.

**A mano.** Copia las carpetas de `skills/` a `~/.claude/skills/`, o a `.claude/skills/` de un proyecto.

Instala las seis: se apoyan entre sí. Los scripts usan Python 3.9 o superior; solo `revisar_movimiento.py` necesita además Playwright.

**Opcional: [graphify](https://github.com/Graphify-Labs/graphify).** En proyectos ya creados de tamaño mediano o grande, `forja-docs` puede usarlo para ver qué depende de qué. Pregunta antes de instalarlo y no lo necesita para funcionar.

## Usar

No hay comandos que aprender. Dos formas de partir:

- **Proyecto nuevo:** «Quiero partir un proyecto desde cero con forja. Es una app para…»
- **Proyecto ya creado:** «Adopta este repo con forja.» Lo entiende y documenta sin cambiar código, y arma un programa de qué skill va en cada paso.

Para un trabajo de una sola capa, llama directo a esa skill: «usa forja-db, este listado demora 8 segundos».

El avance queda escrito en tu proyecto (`docs/`, `memory/`, `audit/`). En un chat nuevo basta con decir «sigamos con el proyecto».

La guía completa, con el recorrido de cada caso e instrucciones para copiar, está en [`docs/index.html`](docs/index.html). GitHub muestra su código: descárgala y ábrela en el navegador.

## Qué esperar

- Se detienen antes de lo que cuesta deshacer: motor y modelo, acceso, dirección visual, producción.
- Las auditorías son de solo lectura y entregan tareas numeradas (`DB-01`, `BE-01`, `DSP-01`, `UI-01`, `DEP-01`).
- `[x]` significa comprobado. Lo que no se pudo probar queda `[~]`.
- Las cotizaciones usan precios con fuente y fecha, verificados el 30 de diciembre de 2026. Son una estimación: se confirman en la fuente antes de contratar.
- Gráficos solo con Highcharts o EvilCharts. Highcharts pide licencia para uso comercial.

**Estado:** las piezas se probaron por separado. Todavía no hay un proyecto real dirigido por `forja` de principio a fin, ni se ha probado el aviso automático de `forja-docs` dentro de Claude Code. Ninguna auditoría reemplaza una revisión de seguridad independiente.

## Mantener

Edita en `skills/` y vuelve a crear los paquetes:

```bash
python3 herramientas/empaquetar.py
claude plugin validate .
```

## Créditos

Escritas desde cero, con ideas de estos proyectos: [impeccable](https://github.com/pbakaus/impeccable), [logo-design-skill](https://github.com/kaankiziltug/logo-design-skill), [modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance), [web-animation-skills](https://github.com/iart-ai/web-animation-skills), [typography-skills](https://github.com/jpoindexter/typography-skills), [awesome-ux-skills](https://github.com/tommyjepsen/awesome-ux-skills), [ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill), [diagram-design](https://github.com/cathrynlavery/diagram-design), [pg-aiguide](https://github.com/timescale/pg-aiguide), [supabase/agent-skills](https://github.com/supabase/agent-skills), [skill-dba](https://github.com/u1pns/skill-dba), [ReinvyLibrary](https://github.com/Reinvy/ReinvyLibrary), [fastapi-best-practices](https://github.com/zhanymkanov/fastapi-best-practices), [django-best-practices](https://github.com/Suraj1089/django-best-practices) y [agent-nestjs-skills](https://github.com/Kadajett/agent-nestjs-skills).

Las librerías que recomiendan (shadcn/ui, Arc, beUI, affectUI, BoardUI, Astryx, transitions.dev y otras) no vienen incluidas y tienen su propia licencia.

## Licencia

[MIT](LICENSE). Puedes usarlas, modificarlas y compartirlas, también en proyectos comerciales, si conservas el aviso de autoría.
