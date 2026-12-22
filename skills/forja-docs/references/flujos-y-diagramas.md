# Flujos y diagramas

## Un flujo por archivo
`docs/flujos/<nombre>.md`, con la plantilla `flujo.md`: título en palabras de quien usa el sistema ("Llega una lectura", no "IngestService"), una o dos frases, un diagrama, qué pasa si falla y dónde está en el código. Entre 3 y 7 flujos cubren casi cualquier proyecto.

El orden en el sitio es alfabético por archivo: usa `01-`, `02-` si importa.

## Qué diagrama

| Quieres mostrar | Usa |
|---|---|
| Quién le habla a quién, en orden | `sequenceDiagram` |
| Decisiones y ramas | `flowchart TD` |
| Piezas del sistema y conexiones | `flowchart LR` |
| Tablas | DBML (`references/datos.md`) |
| Estados, despliegue, línea de tiempo y otros | `diagram-design` |
| Tres pasos seguidos | Una lista. No necesita dibujo |

Hasta 9 nodos. Con más, uno general y otro de detalle. Cada flecha dice algo que el dibujo solo no diga. Nombres que la gente reconozca y siempre el camino de error en los flujos críticos.

## Mermaid en el Markdown
GitHub lo dibuja y los agentes lo leen como texto. El sitio lo redibuja con el sistema de diseño, sin cargar Mermaid. Admite:
- **`flowchart`/`graph`:** `[caja]`, `(borde)`, `{decisión}`, `[(datos)]`, `[[subproceso]]`, `subgraph`, flechas con texto, punteadas, `&`. El subgrafo aparece como rótulo dentro del nodo.
- **`sequenceDiagram`:** participantes, mensajes, `alt/else`, `opt`, `loop`, `par`, notas. También sale como lista de pasos, para quien no ve el dibujo.

Si usas otro tipo, el sitio muestra el código y avisa al generar.

## diagram-design (opcional, de Cathryn Lavery, licencia MIT)
54 tipos de diagrama con más cuidado editorial. Vale la pena para las 2 o 3 piezas que verá gente de fuera; para el resto, Mermaid se mantiene solo.

Instalación, si la persona quiere: `npx skills add cathrynlavery/diagram-design`, o en Claude Code `/plugin marketplace add cathrynlavery/diagram-design` y `/plugin install diagram-design@diagram-design`. No la instales sin preguntar.

1. Dale los tokens del proyecto antes del primer diagrama (su guía de estilo lo pide). Así respeta el sistema de diseño.
2. Pide el diagrama y exporta desde la carpeta de esa skill: `python3 scripts/export_svg.py diagrama.html <repo>/docs/diagramas/01-despliegue.svg`.
3. El sitio lo muestra en "Diagramas", con el `<title>` del SVG como título. Es una imagen fija: no cambia con el modo oscuro y usa las fuentes del equipo de quien mira.
4. Guarda también el HTML fuente en `docs/diagramas/`, para poder editarlo.
