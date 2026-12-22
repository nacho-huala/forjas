# Sitio HTML para personas

```bash
python3 $S/construir_sitio.py .     # escribe docs/sitio/index.html
```
Un solo archivo, sin servidor ni internet: se abre con doble clic, se adjunta o se sube a cualquier hosting estático. Tiene modo oscuro, teclado, impresión y funciona sin JavaScript.

| Sección | Sale de |
|---|---|
| Hoy: qué es, foco, qué sigue, prioridad alta, terminado | README, `STATE.md`, `BACKLOG.md` |
| Cómo está armado | `docs/ARCHITECTURE.md` |
| Flujos | `docs/flujos/*.md` |
| Datos, por partes, con ficha de cada tabla y buscador | `docs/db/*.dbml` |
| Diagramas | `docs/diagramas/*.svg` |
| Pendiente, con filtro, y avance de auditorías | `BACKLOG.md`, `audit/*/ACTIVE_PLAN.md` |
| Decisiones, Hallazgos | `DECISIONS.md`, `DISCOVERIES.md` |
| Guías | README, CONTRIBUTING y otros `docs/*.md` |

Una sección sin fuente no aparece. Si algo se ve mal, corrige el `.md` y regenera; **nunca edites el HTML**.

## Conectar el sistema de diseño
Si el proyecto tiene tokens CSS, es obligatorio usarlos. Copia `assets/plantillas/sitio.json` a `docs/sitio.json`:

1. Busca los tokens: `design_system/`, `globals.css`, `tokens.css`, `@theme`. Lee la documentación del sistema para saber qué token cumple cada papel; no adivines por el color.
2. En `css`, los archivos que **definen** variables. El sitio copia solo las declaraciones (`:root`, `.dark`, `[data-theme]`, `@theme`), sin arrastrar reglas ni Tailwind.
3. En `variables`, conecta cada papel con `var(--token)`. Nunca un color literal si existe token: dejaría de seguir al sistema.

| Papel | Dónde se usa |
|---|---|
| `fondo`, `superficie` | Página; bloques y nodos |
| `tinta`, `tenue` | Texto; texto secundario y líneas de diagramas |
| `linea` | Bordes suaves |
| `acento`, `sobre-acento` | Enlaces, selección y "Lo que sigue"; texto encima |
| `alerta` | Prioridad alta, borrado en cascada |
| `fuente`, `fuente-titulo`, `fuente-codigo`, `radio` | Tipografía y esquinas |

- **Fuentes de `next/font` o de un CDN no viajan al archivo.** Si la licencia lo permite, incluye el `.woff2` en `fuentes`; queda incrustado. Si no, deja una pila con respaldo.
- Si el proyecto no tiene modo oscuro, `"modo_oscuro": false`. Si lo define con otro selector que no sea `.dark` o `[data-theme="dark"]`, usa `variables_oscuro`.
- Contraste: `tinta`, `tenue`, `acento` y `alerta` sobre `fondo`, `tinta` sobre `superficie` y `sobre-acento` sobre `acento` necesitan 4,5:1. Si `forja-ui-ux` está instalada, su `scripts/contraste.py` lo mide. Si un token del proyecto no llega, elige otro del sistema y avisa; no inventes uno.

Para algo a medida (sección nueva, gráfico, integrarlo en la app como ruta), usa `forja-ui-ux` con los componentes del proyecto y las mismas fuentes en Markdown. Los gráficos de datos siguen su regla: Highcharts o EvilCharts.

## Otras opciones de sitio.json
`titulo`, `descripcion`, `repo` y `rama` (convierten rutas en enlaces a GitHub), `guias` (lista y orden), `excluir` (archivos que no deben salir), `idioma`.

## Antes de compartirlo
El sitio incluye pendientes, fallas conocidas y el esquema de la base. Para el equipo está bien; para un cliente o público, no. Pregunta quién lo verá y usa `excluir`, por ejemplo `["memory/BACKLOG.md", "memory/DISCOVERIES.md", "audit/db/ACTIVE_PLAN.md"]`. Lleva `noindex`, que no es protección: si es privado, hospédalo con acceso restringido.

El generador se detiene si reconoce una credencial. Reconoce formatos comunes, no todos.

## Mantenerlo al día
- `--comprobar` termina con error si el sitio no refleja las fuentes. Para CI, copia `scripts/` y `assets/` de esta skill juntas a `tools/forja-docs/`; en CI la skill no existe.
- Dos formas, elige una: versionar `docs/sitio/` y comprobarlo en CI, o ignorarlo en git y generarlo al publicar. La segunda evita conflictos entre ramas.
- El sitio marca la fecha del último cambio de sus fuentes, no la de generación.

## Revisión visual
Ábrelo y mira, en claro, oscuro y a 390 px: que la portada se entienda en 10 segundos sin conocer el proyecto, que ningún diagrama tenga más de 8 tablas o 9 nodos, que no haya texto cortado y que los colores sean los del producto. Resuelve todos los `Aviso` del generador.
