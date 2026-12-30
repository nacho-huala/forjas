# Modo Forjar: sistema desde cero

Objetivo: que otra persona, u otro agente, pueda construir una pantalla nueva sin inventar ningún valor.

Pasos: 1 Brief · 2 Dirección (pausa) · 3 Marca · 4 Base · 5 Tokens · 6 Componentes · 7 Gráficos · 8 Vitrina y documentación · 9 Cierre

## 1. Brief

Extrae primero todo lo que ya dicen el proyecto y la conversación. Pregunta solo lo que falte, máximo siete cosas y en un mensaje:

**Dos se preguntan siempre**, si no están respondidas: qué temas (claro, oscuro o ambos, y cuál manda) y qué referencias visuales hay (imágenes, webs, estilos, y qué evitar). Luego, según falte:

1. Qué hace el producto, quién lo usa y en qué situación (escritorio ocho horas al día, móvil en la calle…).
2. Superficie principal: persuadir (landing), operar (app, dashboard), leer (docs) o vivir una experiencia (portafolio). Define densidad y cuánta expresividad cabe.
3. Tres a cinco adjetivos. Si dio referencias, dedúcelos tú y confírmalos.
4. Marca existente: logo, colores, tipografías, URL.
5. Uso comercial y licencias disponibles.

Si el usuario prefiere rapidez, declara supuestos y avanza. Con impeccable instalada, su `init` guarda esto en `PRODUCT.md`; no hagas la entrevista dos veces.

## 2. Dirección visual (pausa)

Propón **dos o tres direcciones realmente distintas**, no tres tonos de la misma. Cada una lleva: una idea en una frase, tipografías, paleta, forma (radios, bordes, elevación), densidad y carácter del movimiento, más el riesgo honesto de elegirla.

Parte de las referencias entregadas (`referencias-visuales.md`) y di qué tomó cada dirección de ellas. Muestra cada dirección en los temas pedidos: hay ideas que funcionan solo en uno.

Muéstralas renderizadas: una página HTML con el **mismo** fragmento real del producto en cada dirección (encabezado, formulario, tabla o tarjeta, con textos del dominio). Comparar muestras de color sueltas no permite decidir.

Evita lo que delata un diseño generado sin criterio, salvo que el brief lo pida: degradado violeta-azul, fondo crema por reflejo, tarjetas dentro de tarjetas, icono en cuadrado redondeado sobre cada título, texto con degradado, brillos de color en oscuro, la misma sans geométrica de siempre. La pregunta útil: ¿esta dirección serviría igual para cualquier otro producto? Si sí, falta punto de vista.

Recomienda una y espera la elección.

## 3. Marca

Si no hay logo y el usuario lo quiere, usa la skill logo-design (`references/skills-aliadas.md`). Tiene su propia pausa: muestra conceptos y espera. El color de marca nace aquí y alimenta los tokens; no al revés. Guarda los SVG en `design_system/brand/` con un componente `Logo` (variantes: símbolo, horizontal, monocromo).

Si no quiere logo ahora, sigue con el nombre en la tipografía de títulos y anota la brecha.

## 4. Base de componentes

Primero la caja: `references/caja-de-herramientas.md` convierte el brief en un subconjunto de librerías, skills y MCP. Luego `references/librerias.md` para el detalle. La base es shadcn/ui salvo una razón escrita; suma hasta dos complementos. Para las 3 a 5 piezas que más definen el producto, muestra opciones del catálogo funcionando y deja que el usuario elija. Presenta la elección en una tabla corta: qué aporta cada una, licencia, y qué descartaste y por qué. El criterio es **cuánto de la web queda estandarizado** con esa base, no cuántos efectos trae. Haz la lista de piezas que el producto repite y marca de dónde sale cada una; lo que ninguna cubra se hace con Tailwind y tus tokens.

Verifica compatibilidad con la versión de React y con Tailwind del proyecto antes de instalar.

Si aún no existe proyecto, propón Next.js (App Router) con TypeScript y Tailwind v4, y confirma antes de crearlo.

## 5. Tokens

Tres capas. Los componentes consumen solo la semántica; así un cambio de marca o tema no toca componentes.

| Capa | Ejemplo | Quién la usa |
|---|---|---|
| Primitiva | `--blue-600: oklch(…)` | Solo la capa semántica |
| Semántica | `--color-primary`, `--color-primary-foreground` | Componentes y pantallas |
| De componente | `--button-radius` | Solo si un componente se aparta por una razón real |

Si la base ya trae nombres (shadcn, Astryx, BoardUI), **conserva los suyos** y asígnales tus valores. Crear un segundo vocabulario obliga a mantener una traducción para siempre.

Cubre:
- **Color:** fondo, superficie, superficie elevada, texto, texto secundario, borde, foco, primario, y éxito, aviso, peligro e información. Cada color de relleno con su `-foreground`. Solo los temas pedidos. Si son ambos, diseñados por separado: el oscuro no es el claro invertido. Baja la saturación, eleva superficies con luz en vez de sombra, y revisa imágenes, logo y gráficos. Evita el destello al cargar aplicando el tema antes del primer pintado (`next-themes` lo resuelve).
- **Gráficos:** `--chart-1` a `--chart-6` (ver `graficos.md`).
- **Tipografía:** sigue `tipografia.md`. Elige y comprueba la fuente con `fuente.py`; genera la escala con `escala.py`, con tamaño, interlineado y tracking juntos; define pesos permitidos. Cifras tabulares para datos.
- **Espacio:** escala base 4, con pocos pasos y uso documentado.
- **Forma:** radios, bordes, sombras. Un radio interior es menor que el del contenedor.
- **Movimiento:** parte de `assets/motion.css`; recetas en `assets/animaciones.css` y criterio en `animacion.md`.
- **Capas y puntos de quiebre:** `z-index` con nombre (dropdown, sticky, overlay, modal, toast).

Ejecuta `contraste.py` en los temas elegidos antes de construir componentes. Arreglar un token cuesta un minuto; arreglarlo con treinta componentes encima, no.

## 6. Componentes

Construye por tandas y verifica cada una:

1. **Cimientos:** Text/Heading, Icon, Stack/Grid, Button, IconButton, Link.
2. **Formularios:** Field (etiqueta, ayuda, error), Input, Textarea, Select, Checkbox, Radio, Switch, DatePicker si hace falta.
3. **Superficies y capas:** Card, Dialog, Drawer, Popover, Tooltip, DropdownMenu, Toast.
4. **Datos y navegación:** Table, Tabs, Pagination, Badge, Avatar, Sidebar/TopNav, EmptyState, Skeleton.
5. **Patrones del dominio:** lo que este producto repite.

No construyas lo que nadie va a usar: el inventario sale de las pantallas reales. Diez componentes impecables valen más que cincuenta a medias.

**Un componente está terminado cuando:**
- Tiene todos los estados que le aplican: reposo, hover, foco visible, presionado, deshabilitado, cargando, error, vacío, seleccionado.
- Usa solo tokens. Sin colores ni duraciones literales.
- Funciona con teclado y tiene nombre accesible. Parte de primitivas probadas (las de la base) para diálogos, menús y selects; no reimplementes el manejo de foco.
- Cumple las reglas de oro (`reglas-de-oro.md`) y, si es formulario, capa, tabla o aviso, lo que pide `ux.md`.
- Resiste textos largos, 360 px y zoom de 200 %.
- API pequeña y coherente: los mismos nombres (`variant`, `size`, `isLoading` o el equivalente de la base) en todo el sistema. Acepta `className` y `ref`.
- Está exportado, tipado y en la vitrina.

Antes de escribir un patrón web (diálogo, popover, animación de entrada, contenedor adaptable), consulta Modern Web Guidance: muchas veces la plataforma ya lo resuelve sin JavaScript.

## 7. Gráficos

Solo si el producto muestra datos. Sigue `graficos.md`.

## 8. Vitrina y documentación

```
design_system/
├── tokens/          primitives.css · semantic.css · motion.css · index.css
├── components/      un directorio por componente
├── patterns/        composiciones del dominio
├── charts/          adaptador único de gráficos
├── brand/           logo y componente Logo
├── README.md        cómo usarlo, cómo ampliarlo, licencias de terceros
└── index.ts         exports públicos
```

Adapta la estructura si la base impone otra (por ejemplo, `components/ui` en shadcn); no muevas carpetas que su CLI necesita.

- **Vitrina:** una ruta interna (`/design-system`), o Storybook si ya existe, con tokens y cada componente en todos sus estados, en los temas elegidos. Es la prueba visual. Excluye la ruta de producción si no debe ser pública.
- **`DESIGN.md`** en la raíz: las decisiones y sus porqués, para que cualquier agente siga la línea. Con impeccable, usa `document`.
- **`AGENTS.md` o `CLAUDE.md`:** añade tres o cuatro líneas: dónde está el sistema, que se usa antes que HTML crudo, y que las brechas se construyen allí. No sobrescribas lo existente.
- **Licencias:** lista cada componente de terceros con su origen y licencia en el README del sistema.

## 9. Cierre

Escribe `audit/ui/…_plan-ds-forja.md` con la plantilla. Ejecuta la verificación de SKILL.md. Si hay pantallas anteriores, ofrece pasar a Migrar.
