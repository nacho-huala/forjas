# Animación web

Las reglas de oro definen **qué** movimiento vale la pena. Aquí está **cómo** hacerlo sin que tironee, maree ni agregue peso.

Contenido: Decidir · Elegir herramienta · Tiempos · Rendimiento · Movimiento reducido · Scroll · Transiciones de página · Entrar y salir · GSAP · Texto · SVG · Lottie · Vidrio · ASCII · Orden de trabajo · Revisar · Fuentes

## Decidir

Una animación se queda si responde una de estas: ¿qué cambió?, ¿de dónde salió esto?, ¿funcionó mi acción?, ¿hacia dónde voy? Si solo "da vida", vale en una landing, una vez, y no en una pantalla que se usa cien veces al día.

- **App o panel:** solo respuesta y continuidad. Nada se mueve por su cuenta.
- **Landing o portafolio:** un momento protagonista bien hecho. Que todas las secciones suban y aparezcan es la marca de lo genérico.
- **Antes de animar, que funcione quieto.** Lo animado parte de contenido visible: si el script falla, la página se lee igual.

## Elegir herramienta

De arriba hacia abajo; detente en la primera que alcance.

| Necesidad | Herramienta | Peso |
|---|---|---|
| Hover, presionar, abrir, cerrar, desplegar | CSS: `transition`, `@starting-style`; recetas en `assets/animaciones.css` y transitions.dev | 0 |
| Aparecer al hacer scroll, barra de avance, escena fija | CSS: `animation-timeline`. Baseline desde octubre de 2026 | 0 |
| Pasar de una página o vista a otra | `<ViewTransition>` de React | 0 |
| Arrastrar, resortes interrumpibles, reordenar listas, elemento que viaja entre componentes | Motion (`motion/react`, MIT) | Medio |
| Secuencias largas y precisas, texto por líneas, transformar formas, recorridos | GSAP | Medio |
| Animación hecha por un ilustrador en After Effects | dotLottie | Alto: motor WASM |
| 3D o partículas | Three.js u otro lienzo | Alto |

**Una librería de animación por proyecto, además de CSS.** Motion y GSAP juntas solo si cada una hace algo que la otra no, y nunca sobre el mismo elemento.

**Licencia de GSAP:** gratis también para uso comercial, con todos sus complementos. No se puede usar para construir un creador visual de animaciones sin código que compita con Webflow. https://gsap.com/standard-license

## Tiempos

Salen de `assets/motion.css`; no escribas números sueltos.

| Qué | Duración | Curva |
|---|---|---|
| Presionar, hover | 100–150 ms | `--ease-snappy` |
| Tooltip, cambio de icono, salidas | 150 ms | Entrada rápida |
| Menú, diálogo, pestañas | 200–250 ms | `--ease-smooth` |
| Panel grande, cambio de página | 300–400 ms | `--ease-smooth` |
| Momento protagonista | Hasta 900 ms, una vez | A medida |

Salir siempre más rápido que entrar. Escalonar 30–50 ms por elemento, y máximo 6: el décimo no debe esperar medio segundo. `linear` solo para rotación constante y lo ligado al scroll.

## Rendimiento

Anima `transform` (`translate`, `scale`, `rotate`) y `opacity`: los resuelve la tarjeta gráfica. Lo demás recalcula o repinta en cada cuadro.

| En vez de | Usa |
|---|---|
| `top`, `left`, `margin` | `translate` |
| `width`, `height` | `scale` si el contenido no se deforma; si no, FLIP: `layout` en Motion, `Flip` en GSAP, o una transición de vista |
| `height: auto` | `grid-template-rows: 0fr → 1fr`. Recalcula: solo en bloques pequeños |
| `box-shadow` | `opacity` de un pseudoelemento con la sombra ya pintada |
| `filter: blur()` grande | Fundir dos capas |

- **Leer y luego escribir.** Medir (`getBoundingClientRect`, `offsetWidth`) y cambiar estilos alternadamente en un bucle obliga a recalcular en cada vuelta. Primero todas las lecturas.
- `will-change` justo antes y se quita después. Puesto en todo, gasta memoria y empeora.
- Pausa lo que no se ve con `IntersectionObserver`, y detén los bucles con la pestaña oculta.
- Seguir el cursor con `setState` renderiza en cada movimiento: usa `useMotionValue`, `gsap.quickTo` o variables CSS.
- Prueba con la CPU ralentizada 4 veces en DevTools. En tu equipo todo va fluido.

## Movimiento reducido

No es apagar todo: es quitar lo que marea y conservar lo que orienta.

| Nivel | Ejemplos | Con `prefers-reduced-motion: reduce` |
|---|---|---|
| Marea | Parallax, zoom o desplazamiento de áreas grandes, giros, 3D, scroll suavizado, escenas fijadas | Se elimina |
| Molesta | Entradas que suben, rebotes | Fundido de 150 ms o menos, en el lugar |
| Orienta | Opacidad, color, foco, indicador de carga | Se conserva |

- **Pide permiso en vez de disculparte:** escribe lo grande dentro de `@media (prefers-reduced-motion: no-preference)`.
- El CSS no alcanza a JavaScript: `gsap.matchMedia()`, `MotionConfig reducedMotion="user"`, y no crear Lenis.
- Evita el reinicio global `* { animation: none !important }`: quita también los indicadores de carga y puede dejar colgado el código que espera `transitionend`.
- **Lo que se mueve solo por más de 5 segundos lleva botón de pausa** para todos (WCAG 2.2.2, nivel A). Pausar con el cursor no basta.
- Nada destella más de 3 veces por segundo.

## Scroll

**CSS primero.** Aparecer, avance y escena fija están en `assets/animaciones.css` (recetas 1, 2 y 9).

**Fijar una sección:** `position: sticky` con `animation-timeline`. En la prueba hecha para esta skill, la misma escena fijada con ScrollTrigger dio un CLS cercano a 1, y con CSS, 0. Si necesitas ScrollTrigger por la secuencia, mide el tuyo con `revisar_movimiento.py`.

**Scroll suavizado (Lenis): por defecto, no.** Cambia algo que la persona ya sabe usar y choca con teclado, búsqueda en la página y anclas. Solo en piezas expresivas, si lo piden, y nunca en una app. Con GSAP, **un solo reloj**:
```js
const lenis = new Lenis();
const paso = (t) => lenis.raf(t * 1000);   // GSAP da segundos; Lenis espera milisegundos
lenis.on("scroll", ScrollTrigger.update);
gsap.ticker.add(paso);
gsap.ticker.lagSmoothing(0);
// al desmontar: gsap.ticker.remove(paso); lenis.destroy();
```
Si vibra, casi siempre hay además un `requestAnimationFrame` moviendo a Lenis. Marca con `data-lenis-prevent` los diálogos y listas con scroll propio.

No secuestres el scroll: ni saltos de sección obligados ni contenido que exige varias vueltas de rueda para pasar.

## Transiciones de página

En Next.js 16.4 o posterior funciona sin configuración. En 16.2 y 16.3 revisa si hace falta `experimental.viewTransition`. Sin soporte del navegador, la página cambia sin animar.

```tsx
import { ViewTransition } from "react";

// En cada page.tsx, no en el layout: el layout no se desmonta y nunca dispara entrada ni salida
<ViewTransition enter="cambia" exit="cambia" default="none">
  <main>…
    {/* Mismo name en lista y detalle: el elemento viaja de uno a otro */}
    <ViewTransition name={`foto-${id}`} share="viaja" default="none"><Foto /></ViewTransition>
  </main>
</ViewTransition>
```
Las clases `cambia` y `viaja` están en la receta 8. En `globals.css`:
```css
::view-transition { pointer-events: none; }              /* no se pierden clics */
::view-transition-group(encabezado) { animation: none; z-index: 100; }
::view-transition-old(encabezado) { display: none; }     /* con style={{ viewTransitionName: "encabezado" }} */
::view-transition-new(encabezado) { animation: none; }
```
- Sin `default="none"`, cada elemento con nombre se anima en **cualquier** transición. Con él, no olvides `share`.
- Los `name` son únicos por página. En listas, incluye el id.
- Atrás y Adelante del navegador no animan: es así por diseño.
- Deslizar de lado solo si hay jerarquía (entrar, volver). Entre pestañas, fundido.
- **No uses el truco de `FrozenRouter` con `AnimatePresence`.** Circula en muchas guías, depende de un archivo interno de Next y se rompe al actualizar. Si ya está en el proyecto, regístralo como brecha.
- Más recetas: `npx skills add vercel-labs/agent-skills --skill vercel-react-view-transitions`.

## Entrar y salir

- `<dialog>` y `popover`: receta 3, con `@starting-style` y `allow-discrete`. Incluye la salida sin librería.
- Con Motion, `AnimatePresence` envuelve la condición, no va dentro de ella, y cada hijo lleva una `key` estable. En listas y toasts, `mode="popLayout"`.
- `layout` deforma radios y textos al escalar: pon `borderRadius` en `style`, y `layout="position"` en el texto.
- El foco no espera a la animación, y lo que sale deja de recibir clics de inmediato.
- Cargando → listo → error: el mismo elemento cambia de forma; no desaparece uno y aparece otro.

## GSAP

```tsx
"use client";
gsap.registerPlugin(useGSAP, ScrollTrigger, SplitText);

const raiz = useRef<HTMLElement>(null);
useGSAP(() => {
  const mm = gsap.matchMedia();
  mm.add("(prefers-reduced-motion: no-preference)", () => { /* líneas de tiempo aquí */ });
}, { scope: raiz });   // limpia todo al desmontar
```
- **`useGSAP` siempre en React.** Sin limpieza, cada navegación deja disparadores vivos.
- Una línea de tiempo en vez de tweens con `delay`. Posiciones: `"<"` junto con el anterior, `"-=0.3"` se traslapa.
- Ligado al scroll: `ease: "none"`.
- `gsap.from()` parte escondiendo: si el script demora, hay parpadeo. Define el estado inicial en CSS dentro de `no-preference`.
- `ScrollTrigger.refresh()` tras cargar imágenes o fuentes. `markers: true` solo en desarrollo.
- Importa solo los complementos que uses, y cárgalo en la ruta que lo necesita, no en el layout.

## Texto

- Por líneas o palabras; por letras solo en una palabra corta. Nunca en párrafos.
- `SplitText.create(el, { type: "lines", mask: "lines", autoSplit: true, onSplit })`: vuelve a cortar al cargar la fuente o cambiar el ancho, y conserva el texto legible para lectores de pantalla. Compruébalo igual.
- El titular principal no espera a la animación para existir: afecta la métrica LCP.
- Contadores: `tabular-nums` y ancho reservado. El valor real está en el HTML.

## SVG

- **Dibujarse:** `pathLength="1"` y receta 5. Solo funciona en trazos, no en rellenos.
- **Transformar una forma en otra:** `MorphSVGPlugin` de GSAP. Entre dos iconos basta el fundido de la regla de oro 3.
- **Seguir un camino:** `offset-path` en CSS, o `MotionPathPlugin`.
- El SVG va en el HTML, no en `<img>`, si CSS debe alcanzarlo. Al optimizar con SVGO, conserva `viewBox` y los `id` en uso.
- `transform-box: fill-box; transform-origin: center` para girar una pieza sobre sí misma.
- Informativo: `role="img"` y `<title>`. Decorativo: `aria-hidden="true"`.

## Lottie

Solo si existe un archivo animado que lo justifique: el motor pesa más que muchas páginas enteras. Para un icono, CSS.
- `@lottiefiles/dotlottie-react`, formato `.lottie`, cargado con `dynamic(() => …, { ssr: false })` y al acercarse a la pantalla.
- Reducido: `autoplay={false}` y un cuadro representativo. Si se repite, botón de pausa.
- Define ancho y alto para que nada salte. Colores por tema, no un archivo por color.
- Los archivos de LottieFiles tienen licencia por animación: revísala.

## Vidrio

Decoración cara: `backdrop-filter` vuelve a desenfocar lo que hay detrás en cada cuadro. Solo si es parte de la dirección elegida, en una o dos superficies y nunca apiladas.
- Necesita algo detrás que desenfocar; sobre fondo plano no se nota.
- Contraste medido contra la zona **más clara y más oscura** que puede quedar detrás. Suele faltar una capa semiopaca bajo el texto.
- Alternativa sólida con `@media (prefers-reduced-transparency: reduce)` y `@supports not (backdrop-filter: blur(1px))`.
- Al pasar el cursor anima `translate` o fondo, no el radio del desenfoque.

## ASCII

Para una pieza de marca técnica o una CLI. Las celdas son más altas que anchas: usa cerca de la mitad de filas que de columnas. A 12–20 cuadros por segundo basta. `aria-hidden="true"` y una descripción aparte: un lector de pantalla leería cada signo.

## Orden de trabajo

1. Diseño quieto aprobado y tokens de movimiento definidos.
2. Lista corta: elemento, qué comunica, disparador, herramienta, versión reducida. Lo que no tenga "qué comunica", se borra.
3. Primero respuesta y estados. El momento protagonista, al final.
4. En Pulir, animar lo que hoy está quieto es una propuesta visual, salvo las reglas de oro.
5. Si es una pieza a medida, muestra **dos variantes funcionando**. El movimiento no se evalúa descrito.

## Revisar

```bash
python3 <carpeta-de-esta-skill>/scripts/revisar_movimiento.py http://localhost:3000 --clic "#abrir" --fotos /tmp/mov
```
Recorre la página en modo normal y reducido. Informa qué se anima, si recalcula, qué no tiene fin, qué sigue moviéndose con movimiento reducido y el salto de contenido. No juzga si ayuda: para eso mira las capturas y usa la página.

- [ ] Interrumpir a la mitad (abrir y cerrar rápido) no deja nada a medias.
- [ ] Con teclado se ve lo mismo que con el cursor.
- [ ] En un teléfono de gama media, sin tirones.
- [ ] A la décima vez no molesta.

## Fuentes
Síntesis propia a partir de [web-animation-skills](https://github.com/iart-ai/web-animation-skills) de iart.ai (MIT), la guía de transiciones de Next.js 16, web.dev y WCAG 2.2. Se aparta de esa colección donde quedó atrás: el scroll ligado hoy es CSS nativo, y las transiciones de página, `<ViewTransition>`. Para ejemplos largos de GSAP, Lottie, vidrio o ASCII: `npx skills add iart-ai/web-animation-skills`.
