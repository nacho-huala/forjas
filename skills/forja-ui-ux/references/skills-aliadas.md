# Skills aliadas

Forja dirige; estas skills aportan oficio especializado. Verificado el 2026-12-22.

| Skill | Aporta | Si falta |
|---|---|---|
| **impeccable** | Criterio visual, crítica, detector de clichés | Usa los criterios de `forjar.md` §2 y `npx impeccable detect` |
| **modern-web-guidance** | Patrones web actuales con sus fallbacks | Consulta directa con `npx`, sin instalar |
| **logo-design** | Logo desde el brief hasta los archivos finales | Ofrece instalarla; no improvises un logo final |

Esta página detalla las tres principales; las demás, y los MCP, están en el catálogo (`caja-de-herramientas.md`).

Mira primero si ya aparecen en la lista de skills disponibles; el nombre puede llevar prefijo de plugin. Si faltan, propone los comandos en un mensaje y espera un sí: escriben en la configuración del agente. En entornos sin terminal, indica el plan B y sigue.

## impeccable
https://github.com/pbakaus/impeccable · Apache-2.0

```bash
npx impeccable install      # recargar el agente después
```

El instalador ofrece un *hook* que revisa cada archivo editado y se ejecuta fuera de la aprobación de comandos del agente. Explícaselo al usuario para que decida.

| Momento | Comando |
|---|---|
| Brief | `/impeccable init` → `PRODUCT.md` |
| Documentar el sistema | `/impeccable document` → `DESIGN.md` |
| Extraer patrones repetidos | `/impeccable extract` |
| Auditoría | `/impeccable audit` y `/impeccable critique` |
| Tipografía, color, espacio | `typeset`, `colorize`, `layout` |
| Movimiento | `animate`, **después** de definir los tokens |
| Pase final | `/impeccable polish` |
| Sin instalar | `npx impeccable detect src/` o con la URL local |

**Cómo conciliar:**
- En Pulir, los hallazgos que cambian la apariencia van a *Propuestas visuales*. `bolder`, `colorize`, `overdrive` y similares son rediseño: solo si el usuario los pide.
- Desaconseja curvas con rebote. Coincide con la regla de oro 4: elasticidad solo en gestos de arrastre.
- Marca como gastadas fuentes muy usadas. Si es la fuente de la marca, se conserva y se registra la excepción.
- `DESIGN.md` y `PRODUCT.md` van en la raíz; los planes de esta skill, en `audit/ui/`. No dupliques contenido: enlaza.

## Modern Web Guidance (Chrome)
https://developer.chrome.com/docs/modern-web-guidance · Apache-2.0 · Node 22 o superior

```bash
npx modern-web-guidance@latest install
# o, en Claude Code:
claude plugin marketplace add GoogleChrome/modern-web-guidance
claude plugin install modern-web-guidance@googlechrome
```

Funciona también sin instalar. Busca en inglés, con 2–5 palabras y una sola capacidad por consulta:

```bash
npx -y modern-web-guidance@latest search "light dismiss dialog"
npx -y modern-web-guidance@latest retrieve "<id>"
npx -y modern-web-guidance@latest legacy-scan <ruta> --json   # solo para modernización amplia
```

Consúltala antes de escribir diálogos, popovers, tooltips, validación de formularios, contenedores adaptables, animaciones de entrada y salida, o tema oscuro.

**Cómo conciliar:** si la base ya resuelve el patrón de forma accesible, no lo reemplaces por la versión nativa solo por ser más nueva. Aplícala a lo que construyas tú, y respeta los navegadores objetivo del proyecto.

## logo-design
https://github.com/kaankiziltug/logo-design-skill · MIT · scripts en Python 3

```
/plugin marketplace add kaankiziltug/logo-design-skill
/plugin install logo-design@logo-design-skill
```

1. Entrégale el brief ya reunido, para que no repita preguntas.
2. Genera tres conceptos y se detiene. **Respeta esa pausa** y muéstralos al usuario.
3. Pide el kit completo solo para el concepto elegido.
4. Trae el resultado: SVG a `design_system/brand/`, color de marca a las primitivas, favicon e iconos a la app.
5. Comprueba el logo en ambos temas y el contraste del color de marca como relleno de botón. Un gran color de logo puede fallar como color de texto: crea un tono derivado para la interfaz y conserva el original en la marca.

Su biblioteca de logos es para estudiar, no para copiar. No garantiza disponibilidad como marca registrada: recomienda una búsqueda profesional.

## Otras útiles
- **`transitions-ds`** (transitions.dev): estados y movimiento de componentes. Ver `librerias.md`.
- **`highcharts-react`:** viene dentro de `@highcharts/react`. Ver `graficos.md`.
