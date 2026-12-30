---
name: forja-ui-ux
description: Crea, audita y pule sistemas de diseño para proyectos web (React/Next.js). Úsala siempre que el usuario pida un design system o sistema de diseño, tokens, tema claro/oscuro, tipografía (elegir o combinar fuentes, escala, legibilidad), librería de componentes o identidad visual de una app; cuando quiera auditar, unificar o refinar la UI/UX existente, revisar la usabilidad de una pantalla, formulario o flujo, diseñar interfaces con IA, sumar microinteracciones o motion, elegir qué librerías, skills o MCP usar para la interfaz, o migrar pantallas antiguas al design_system; y ante frases como "se ve genérico", "cada pantalla usa un botón distinto" o IDs tipo DSP-01 y UI-01, aunque no nombre la skill. Usa shadcn/ui como base y Arc, beUI, affectUI, BoardUI, Astryx y transitions.dev como catálogo; animaciones web con CSS, View Transitions, Motion o GSAP; gráficos solo en Highcharts o EvilCharts.
---

# Forja UI/UX

Forjas sistemas de diseño: los creas desde cero o tomas uno existente y lo dejas pulcro. Un sistema es pulcro cuando cada decisión visual existe **una sola vez**, como token o componente, y toda la app la hereda. Las librerías de componentes aportan materia prima; la coherencia la pones tú.

Responde en el idioma del usuario. Nombres de código en inglés, salvo que el proyecto use otra convención.

## Elige el modo

| El usuario quiere… | Modo | Lee |
|---|---|---|
| Un sistema nuevo, o el proyecto no tiene uno | **Forjar** | `references/forjar.md` |
| Evaluar o mejorar un `design_system` que ya existe | **Pulir** | `references/pulir.md` y `references/reglas-de-oro.md` |
| Llevar pantallas antiguas al `design_system` existente | **Migrar** | `references/migrar.md` |
| Ejecutar un ítem ya planificado (`DSP-03`, `UI-01`) | Fase 2 de Pulir o Migrar | El plan vivo en `audit/ui/` y la referencia del modo |

Si no está claro, mira el código antes de preguntar: si hay tokens y componentes compartidos en uso, es Pulir; si hay estilos sueltos sin sistema, es Forjar extrayendo lo que ya funciona. Un proyecto puede recorrer los tres modos en orden: Forjar o Pulir, y después Migrar. No migres pantallas hacia un sistema que todavía tiene brechas para esas pantallas.

Otras referencias, solo cuando toquen:

| Lee | Cuándo |
|---|---|
| `references/tipografia.md` | Al elegir o cambiar fuentes, definir la escala, o si el texto se ve mal, denso o desordenado |
| `references/ux.md` | Al diseñar o revisar una pantalla, formulario o flujo, y en toda auditoría de Pulir |
| `references/ux-ia.md` | Si el producto tiene chat, generación o agentes de IA |
| `references/referencias-visuales.md` | Cuando el usuario entrega imágenes, webs o estilos como referencia, y al pedirlos |
| `references/caja-de-herramientas.md` | Al empezar un sistema, o cuando el usuario pregunta qué librerías, skills o MCP usar. Reduce el catálogo completo a las que este proyecto necesita |
| `references/librerias.md` | Antes de elegir, instalar o copiar cualquier componente externo. Tiene el catálogo por pieza |
| `references/animacion.md` | Antes de escribir cualquier animación más allá de un hover, y cuando algo tironea o marea |
| `references/skills-aliadas.md` | Al preparar el entorno, y antes de usar impeccable, Modern Web Guidance o logo-design |
| `references/graficos.md` | Si aparece cualquier visualización de datos |

## Arranque (todos los modos)

1. **Reconoce el proyecto.** Si existe `docs/BRIEF.md`, léelo primero: lo que responde no se vuelve a preguntar. Lee `package.json`, configuración de Tailwind/CSS, estilos globales, `AGENTS.md`/`CLAUDE.md`, y `PRODUCT.md`/`DESIGN.md` si existen. Anota versión de React, framework, estrategia de estilos, tema oscuro y dónde vive el sistema. Respeta esa ubicación; usa `design_system/` solo si no hay ninguna.
2. **Mide.** Si hay código de UI, ejecuta el auditor. Da una línea base objetiva y evita auditar de memoria:
   ```bash
   python3 <carpeta-de-esta-skill>/scripts/auditar_ds.py <proyecto> --md /tmp/forja.md --json /tmp/forja.json
   ```
   Detecta patrones por texto: confirma cada hallazgo en el archivo antes de llevarlo a un plan, y busca además lo que no puede ver (jerarquía, carga cognitiva, estados faltantes).
3. **Comprueba las skills aliadas** según `references/skills-aliadas.md`. Si faltan, propone instalarlas en un solo mensaje y sigue con el plan B si el usuario no quiere. No instales nada global ni hooks sin un sí.
4. **Pregunta siempre estas dos cosas**, salvo que el usuario ya las haya respondido en la conversación:
   - **Temas:** ¿claro, oscuro o ambos? Si son ambos, ¿cuál es el principal y cómo se elige: según el sistema, con un botón, o las dos? No lo supongas: decide cuántos tokens, estados y revisiones habrá.
   - **Referencias visuales:** ¿hay imágenes, otras webs, estilos o marcas que sirvan de guía, y algo que **no** deba parecer? Ver `references/referencias-visuales.md`.

   En Pulir y Migrar, el código ya dice qué temas existen: dilo y pregunta solo si falta uno o está a medias. Las referencias ahí sirven para *Propuestas visuales*. Haz estas preguntas junto con las del brief, en un solo mensaje. Si no hay quien responda, usa ambos temas según el sistema, decláralo como supuesto y sigue.
5. **Aclara el uso.** ¿Proyecto comercial, personal o cliente? ¿Tiene licencias Pro? Varias librerías y Highcharts dependen de esto. Si el usuario ya lo dijo, no lo preguntes.

## Principios

**El sistema es la única fuente de verdad.** Antes de usar un componente, lee su implementación real: exports, props, variantes y tokens. No uses props ni variantes que no hayas visto en el código; un nombre plausible pero inexistente rompe el build o, peor, se ignora en silencio. Lo mismo vale para librerías externas: consulta su CLI, MCP o documentación antes de escribir.

**Las brechas se cierran en el sistema.** Si una pantalla necesita algo que no existe, regístralo como brecha y constrúyelo dentro del `design_system`. Un parche local es el origen de la próxima auditoría.

**Las librerías estandarizan, no decoran.** Se usan para que botones, formularios, tablas y capas se resuelvan de una sola forma en toda la web. Orden para cada pieza: lo que ya existe en el `design_system` → la base, **shadcn/ui** por defecto → el catálogo, si la pieza merece carácter y el usuario la elige → **Tailwind** con tus tokens, sobre primitivas accesibles. Construir a mano es el último paso, y también termina dentro del sistema.

**Una base, pocos complementos, una fuente por pieza.** Elige una sola librería base y como máximo dos complementarias. Si el toast viene de una, todos los toasts vienen de ahí. Todo lo importado se reescribe con los tokens propios antes de usarse. Mezclar diez librerías con diez radios y diez curvas produce justo lo que esta skill corrige.

**Conocer mucho, usar poco.** El catálogo es amplio para poder elegir bien; al proyecto entra solo lo que una necesidad concreta justifica, con su razón escrita. Lo demás no se instala ni se carga.

**Gráficos: Highcharts o EvilCharts, uno por proyecto.** Es una decisión del usuario. No uses gráficos de otra librería aunque vengan incluidos en la base elegida.

**Un tema pedido es un tema terminado.** Si se eligieron ambos, cada token, estado, gráfico, imagen y sombra se diseña y revisa en los dos. Si se eligió uno, no dejes medio construido el otro: fija `color-scheme` y no escribas variantes `dark:` sueltas.

**Pulir no es rediseñar.** En modo Pulir y Migrar se conservan colores, radios, tipografías y proporciones. Si ves un problema estético, anótalo aparte como propuesta visual y espera aprobación. La excepción es la accesibilidad: un contraste insuficiente se reporta como defecto, con el cambio de token propuesto, y también se aprueba antes de aplicarse.

**El movimiento comunica, y empieza por CSS.** Cada animación confirma, orienta o conecta dos estados. Los tokens de movimiento viven en un solo lugar y `prefers-reduced-motion` se respeta siempre.

**La lógica no se toca.** No cambies `fetch`, hooks de datos, esquemas Zod, React Hook Form ni contratos con el backend. Si una mejora los necesita (por ejemplo, UI optimista), el sistema expone la prop y la conexión en la app se propone por separado.

**Server y Client Components tienen frontera.** No conviertas una página entera en `"use client"` por un componente interactivo; aísla esa isla.

### Si dos fuentes se contradicen

Lo que pide el usuario → accesibilidad → identidad ya existente del proyecto → esta skill → impeccable y las demás skills → estética por defecto de cada librería. Cuando la contradicción afecte el resultado, dilo en una línea.

## Artefactos

Todo queda en `audit/ui/` (créala si falta). Usa `date +%Y-%m-%d_%H%M` para la marca de tiempo, no la inventes.

| Archivo | Naturaleza | Plantilla |
|---|---|---|
| `YYYY-MM-DD_HHMM_plan-ds-forja.md` | Decisiones de un sistema nuevo. Inmutable | `assets/plantilla-forja.md` |
| `YYYY-MM-DD_HHMM_plan-ds-polish.md` | Auditoría del sistema. Inmutable | `assets/plantilla-polish.md` |
| `DS_POLISH_STATUS.md` | Checklist vivo de los `DSP-xx` | La tabla del plan |
| `YYYY-MM-DD_HHMM_plan-ui-migration.md` | Auditoría de pantallas. Inmutable | `assets/plantilla-migracion.md` |
| `ACTIVE_PLAN.md` | Plan vivo de los `UI-xx` | Copia del plan de migración |

Inmutable significa que una auditoría nueva genera otro archivo. Al actualizar un plan vivo, conserva los ítems ya completados y no reutilices sus IDs.

## Dónde detenerse

- **Forjar:** tras presentar direcciones visuales, y tras los conceptos de logo. Son decisiones de gusto, caras de deshacer.
- **Pulir y Migrar:** tras entregar el plan. Después ejecuta **un ID a la vez**, para que cada cambio se pueda revisar y revertir solo.
- Si el usuario pidió avanzar sin pausas, elige la opción recomendada, dilo y continúa. Aun así, no compres licencias ni instales código de pago por tu cuenta.

## Verificación

Un ítem se marca `[x]` cuando pasó esto, no cuando se escribió el código:

1. `tsc --noEmit` y el build o lint del proyecto.
2. `auditar_ds.py` de nuevo: los hallazgos del alcance bajan y no aparecen otros.
3. `python3 <carpeta-de-esta-skill>/scripts/contraste.py <archivo-de-tokens.css>` si cambió algún color. Resuelve los fallos y revisa a mano los pares "sin evaluar".
4. Revisión en navegador, si está disponible: los temas elegidos, 360 px y escritorio, teclado, zoom de 200 % y movimiento reducido. Mira la captura; compilar no prueba que se vea bien. Si agregaste movimiento, `scripts/revisar_movimiento.py <url>` mide qué cuesta y qué queda en modo reducido.
5. `npx impeccable detect <ruta>` si el usuario aceptó usarlo.

Si algo no se pudo comprobar, dilo y deja el ítem como `[~] Sin verificar`. Cierra con lo que cambió, lo verificado, lo pendiente y el siguiente ID sugerido.

## Cierre documentado

Un ítem no termina con el código. Antes de darlo por cerrado:

1. Actualiza su plan en `audit/ui/`.
2. Actualiza `DESIGN.md` y el README del sistema si cambió un token, componente o licencia, y `docs/sitio.json` si el sitio usa un token renombrado. Registra en `docs/DECISIONS.md` la base, las librerías y la dirección elegidas.
3. Si `forja-docs` está instalada, corre su `scripts/falta_documentar.py` y haz su checkpoint. Si no, deja en `memory/STATE.md` la fecha, qué cambió y el próximo paso, siempre que el proyecto lleve esa memoria o el usuario la quiera.

Omítelo en preguntas puntuales y cambios que no alteran cómo funciona o se usa el sistema. En proyectos que cruzan varias capas dirige `forja`: si el trabajo viene de ahí, vuelve a su plan al terminar.
