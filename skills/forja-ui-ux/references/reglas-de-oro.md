# Las 10 reglas de oro

Para cada regla: qué buscar, cómo implementarla y cuándo **no** aplicarla. El oficio técnico está en `animacion.md`. Los valores salen de los tokens de `assets/motion.css` o de los equivalentes del proyecto.

## A. Microinteracciones y movimiento

### 1. Pulse to confirm: respuesta táctil inmediata
- **Buscar:** botones, tarjetas clicables, toggles y confirmaciones sin reacción al presionar.
- **Hacer:** `:active` con `scale(0.97)`–`scale(0.98)` en 100–150 ms. CSS basta; no agregues una librería de animación para esto.
- **No aplicar:** superficies grandes, donde 2 % desplaza muchos píxeles (usa fondo u opacidad), ni elementos deshabilitados.

### 2. Expand the same element: continuidad espacial
- **Buscar:** acordeones, menús, buscadores o tarjetas que aparecen de golpe.
- **Hacer:** que el mismo contenedor cambie de tamaño: `grid-template-rows: 0fr → 1fr`, o `layout` si el proyecto ya usa Motion. El menú nace desde su disparador (`transform-origin`).
- **Cuidado:** animar `height` o `width` recalcula el layout. Resérvalo para elementos pequeños y pruébalo en un equipo lento. El contenido colapsado no debe recibir foco (`inert` o `visibility: hidden`).

### 3. Crossfade icons with blur
- **Buscar:** cambios bruscos: copiar → check, menú → cerrar, play → pausa.
- **Hacer:** ambos iconos superpuestos; opacidad, escala `0.8 → 1` y `blur(2px) → 0` en 150–200 ms.
- **Accesibilidad:** actualiza también el nombre accesible, y anuncia "Copiado" en una región `aria-live`.

### 4. Rubber band past the edge: elasticidad en los límites
- **Buscar:** drawers, sliders y carruseles **arrastrables** con topes secos.
- **Hacer:** amortiguación con spring al pasar el límite, solo durante el gesto o al soltar.
- **Corrección técnica:** `overscroll-behavior` no crea inercia ni rebote. Controla el encadenamiento del scroll: `contain` evita que al llegar al final de un modal se mueva la página. Úsalo para eso, y deja que el sistema operativo ponga la inercia del scroll nativo. No la reemplaces con JavaScript.
- **No aplicar:** rebotes en entradas de modales, menús o textos. El spring es para lo que la mano mueve.

### 5. Reveal with masks: revelado limpio
- **Buscar:** modales, popovers, tooltips o textos con salto brusco o fade plano.
- **Hacer:** `clip-path` o `overflow: hidden` con desplazamiento interno corto (4–12 px), desde el borde o disparador.
- **Cuidado:** `clip-path` recorta sombras y anillos de foco; quítalo al terminar. El tooltip debe ser casi instantáneo: ahí la prisa del usuario pesa más que la coreografía.

### 6. Stage the focus: coreografía de atención
- **Buscar:** modales y drawers donde todo entra a la vez, o con un fondo que distrae.
- **Hacer:** atenuar el fondo; escalonar 30–50 ms: contenedor → contenido → acciones secundarias. Total menor a 300 ms, y la salida más rápida que la entrada.
- **Cuidado:** `backdrop-filter: blur()` a pantalla completa es caro en móviles; atenuar con color logra casi lo mismo. El usuario debe poder actuar sin esperar la animación.

## B. Usabilidad y rendimiento percibido

### 7. Fitts: áreas de impacto
- **Buscar:** botones de icono, checkboxes, acciones de tabla o cierres por debajo de 40×40 px (44×44 en táctil); acciones destructivas pegadas a la principal.
- **Hacer:** conserva el tamaño visual y amplía el área con un pseudoelemento:
  ```css
  .icon-button { position: relative; }
  .icon-button::after { content: ""; position: absolute; top: 50%; left: 50%;
    width: max(100%, 40px); height: max(100%, 40px); translate: -50% -50%; }
  @media (pointer: coarse) { .icon-button::after { width: max(100%, 44px); height: max(100%, 44px); } }
  ```
- **Cuidado:** las áreas ampliadas no deben solaparse con las vecinas: el último elemento robaría clics. `<input type="checkbox">` no admite `::after` de forma fiable; amplía el `<label>`. Un ancestro con `overflow: hidden` recorta el área.
- **Referencia:** WCAG 2.2 pide 24×24 px en nivel AA (2.5.8), con excepciones, y 44×44 en AAA (2.5.5). Menos de 24 es un defecto; entre 24 y 40 es una mejora.

### 8. Hick: menos decisiones simultáneas
- **Buscar:** barras, encabezados de tabla, navegación o formularios con muchas opciones al mismo nivel.
- **Hacer:** una acción primaria por grupo, secundarias en `MoreActions`, y filtros avanzados bajo revelado progresivo.
- **No aplicar:** no escondas lo que se usa a diario. En herramientas para expertos, un menú extra en cada operación cuesta más que la densidad. Si no hay datos de uso, pregunta.

### 9. Doherty: respuesta percibida bajo 400 ms
- **Buscar:** botones, toggles, filtros o tablas que esperan al backend sin mostrar nada.
- **Hacer, por tipo:**

  | Caso | Respuesta |
  |---|---|
  | Acción reversible (like, toggle, favorito) | UI optimista, con reversión y aviso si falla |
  | Envío o guardado | `isLoading` inmediato; el botón conserva su ancho |
  | Carga de datos | Skeleton con la forma real del contenido |
  | Carga normalmente menor a 300 ms | Nada, o espera antes de mostrar el indicador; un destello molesta más |

- **Límites:** el sistema ofrece las props (`isLoading`, `pressed`, `pending`) y el patrón. Conectarlas a FastAPI, por ejemplo con `useOptimistic` de React 19 o la librería de datos ya instalada, es un cambio de la app: proponlo aparte.
- **No aplicar:** nunca seas optimista con pagos, borrados definitivos ni permisos. Mostrar éxito antes de tenerlo sería falso.

### 10. Consistencia y movimiento reducido
- **Buscar:** duraciones y curvas literales dispersas; `transition: all`.
- **Hacer:** tokens centralizados. `transition` nombra sus propiedades; `all` anima cosas que nadie pidió.
- **Movimiento reducido:** elimina desplazamiento, escala, blur y parallax, y conserva opacidad y color breves para que el cambio de estado se entienda. Motion necesita su propia configuración (`MotionConfig reducedMotion="user"`), porque el CSS no alcanza a sus animaciones en JavaScript.

## transitions.dev y los nombres de tokens

La skill `transitions-ds` cubre casi todos estos estados con recetas y adaptadores para Radix y shadcn. Pero sus tokens chocan con los de este sistema: allí `--duration-fast` vale 250 ms; aquí, 150 ms. Pegar su `_tokens.css` tal cual cambiaría en silencio la velocidad de toda la app.

Antes de instalarlo, busca nombres repetidos. Si los hay, conserva los del proyecto y traduce los de la receta:

| transitions.dev | Este sistema |
|---|---|
| `--duration-quick` (150 ms) | `--duration-fast` |
| `--duration-fast` (250 ms) | `--duration-normal` |
| `--duration-slow` (400 ms) | `--duration-slow` |
| `--ease-smooth-out` | `--ease-smooth` |
