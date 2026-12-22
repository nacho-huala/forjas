# Tipografía

Casi todo lo que se ve en una interfaz es texto. Elegir la fuente es la parte menor: la mayoría de los problemas están en tamaño, interlineado, ancho de línea y espacio.

Contenido: Procedimiento · Elegir · Combinar · Escala · Lectura · Interfaz · Detalle · Español · Carga · Adaptable · Variables · Otros idiomas · Auditar · Fuentes

## Procedimiento

En Forjar, después de elegir dirección y antes de los componentes:

1. **Roles.** Cuáles necesita de verdad: titulares, texto, interfaz, datos, código. Casi siempre bastan una familia para todo, o dos, más una monoespaciada si hay código.
2. **Restricciones, antes que gusto:** idiomas, pesos y cursiva reales, cifras tabulares si hay datos, licencia para web (y app, PDF o correo si aplica), peso en KB.
3. **Candidatas:** dos o tres. Descarga el archivo y pásalo por el script:
   ```bash
   python3 <carpeta-de-esta-skill>/scripts/fuente.py archivo.woff2 --idiomas es,en
   ```
4. **Compáralas renderizadas** con textos del producto, a tamaño real: un titular, un párrafo, un formulario y una tabla con números, en los temas pedidos.
5. **Escala:** `scripts/escala.py`, y ajusta a ojo.
6. **Carga** sin salto de contenido.
7. **Revisión** con la lista de *Auditar*.

En Pulir se conserva la tipografía. Cambiar la fuente es una propuesta visual; corregir interlineado, medidas o carga es pulido.

## Elegir

Juzga en el tamaño de uso, no en la muestra del catálogo.

| Rol | Qué exige |
|---|---|
| Texto largo | Contraste de trazo bajo o medio, aberturas abiertas, cursiva real, cómoda a 16–18 px |
| Interfaz densa | Aberturas abiertas, `1 l I` y `0 O` distinguibles, 400/500/600, cifras tabulares |
| Datos | Cifras tabulares, sin excepción |
| Titulares | Carácter. Su comportamiento en pequeño no importa: no la uses allí |
| Código | Monoespaciada con `0 O l 1 I` claros |

- **Serif o sans no es una decisión de legibilidad.** No hay evidencia sólida de que una se lea mejor. Decide por tono y por cómo se dibuja en pantalla.
- **Ninguna fuente es neutra.** Si piden "algo neutro", tradúcelo: que no llame la atención y se lea muy bien.
- **Explica el tono con lo que se ve.** "Moderna" no es una razón. "Trazo uniforme y curvas circulares, por eso se lee técnica" sí.
- **No hay "fuente para dislexia" que supere de forma demostrada a una común bien compuesta.** Ayudan el espacio, líneas cortas y texto alineado a la izquierda.

### Puntos de partida
Con licencia abierta. No son una lista para rotar: si el brief no pide ninguna, busca otra. Confirma cobertura y funciones con `fuente.py`.

| Necesidad | Candidatas |
|---|---|
| Interfaz y datos | Inter, IBM Plex Sans, Source Sans 3, Public Sans, Figtree |
| Marca cercana | Plus Jakarta Sans, Nunito Sans, DM Sans |
| Lectura larga | Source Serif 4, Newsreader, Merriweather, Crimson Pro, Literata |
| Titular con carácter | Fraunces, Bricolage Grotesque, Libre Franklin en pesos altos, Barlow Condensed |
| Código | JetBrains Mono, IBM Plex Mono, Source Code Pro |
| Alta legibilidad | Atkinson Hyperlegible, Lexend |
| Cero descarga | Pila del sistema: `system-ui, sans-serif` |

- **Sin cifras tabulares** en sus archivos web, comprobado en diciembre de 2026: DM Sans, Lexend, Fraunces y Libre Franklin. `tabular-nums` no hará nada. Sirven para marca y texto; para tablas, montos o contadores usa otra familia.
- **Ya tabulares por defecto:** IBM Plex Sans, Source Sans 3, Nunito Sans, Source Serif 4 y Newsreader.
- **Comerciales** (Proxima Nova, Graphik, Futura, Freight): solo con licencia web confirmada. Tenerla en el computador o en Adobe Fonts no autoriza a subir el archivo.
- **Muy gastadas:** Inter, Poppins, Space Grotesk y Playfair Display aparecen en todas partes. Inter en un panel es razonable; como única idea de una landing, es ausencia de idea. Si es la fuente de la marca, se conserva.

## Combinar

Primero, no combinar: una familia con buen rango de pesos y anchos resuelve casi todo. La segunda debe justificar su peso y su licencia.

1. Parte de la fuente **de texto**, que hace el trabajo; la de titulares se adapta a ella.
2. **Contraste claro o unidad, nunca a medias.** Dos sans parecidas se leen como error.
3. **Que compartan algo:** proporción, altura de x, época o autor. Una superfamilia (IBM Plex Sans y Serif, Source Sans y Serif) lo trae resuelto.
4. Júzgalas donde se tocan: titular justo encima de su párrafo. Iguala la altura de x, no el número de tamaño.
5. Ambas deben cubrir los idiomas del producto.

| Funciona | Falla |
|---|---|
| Serif humanista con sans humanista | Dos sans geométricas |
| Titular serif de alto contraste con sans sobria | Dos fuentes con mucho carácter |
| Condensada en titulares con su versión normal en texto | Display usada en subtítulos largos |

## Escala

```bash
python3 <carpeta-de-esta-skill>/scripts/escala.py --base 16 --razon 1.2 --display 48,64
```
Devuelve un bloque `@theme` para Tailwind v4 (o `--formato css`) con tamaño, interlineado y tracking juntos, porque separados se desincronizan.

| Razón | Para |
|---|---|
| 1.125 | Paneles densos, tablas |
| 1.2 | Aplicaciones |
| 1.25 | Producto con marketing |
| 1.333 o más | Documentación, editorial, landings |

- **Pocos niveles.** Cuenta los que el contenido tiene; suelen ser 3 o 4. Más de 10 tamaños en uso significa que no hay escala.
- **El tamaño es el último recurso.** Antes: espacio, peso y color. Un título lleva más espacio arriba que abajo, para pertenecer a lo que sigue.
- **App y landing comparten escala;** la landing suma uno o dos `display` que la app no usa.
- **Nivel de encabezado y aspecto son cosas distintas.** `h1`–`h6` siguen la estructura; el estilo lo da el token.
- Conserva los nombres de la base (`text-sm`, `text-base`). `--estricta` borra los demás tamaños de Tailwind: hazlo solo tras revisar los componentes de terceros.

## Lectura

Tamaño, interlineado y ancho de línea son un sistema: si cambias uno, revisa los otros dos.

| | Valor de partida |
|---|---|
| Cuerpo | 16 px como mínimo en móvil; 17–18 para lectura larga |
| Interlineado | 1.5 en párrafos; más si la línea es larga o la altura de x es grande. Siempre sin unidad |
| Ancho | 45–75 caracteres. En teléfono, unos 40 es normal. Sobre 85 es un defecto |
| Párrafos | Separados por espacio, sin sangría. Una sola señal |
| Alineación | Izquierda. Justificar sin división de palabras abre huecos |

`ch` mide el ancho del `0`, no de una letra media: `65ch` suele dar más de 65 caracteres. Cuéntalos en pantalla.

## Interfaz

- **Tamaños:** 14 px es cómodo en escritorio denso; 12 es el piso para texto que informa. En iOS, un campo con menos de 16 px hace zoom al enfocarse.
- **Interlineado** de etiquetas y botones: 1.2–1.35. Si el texto pasa a dos líneas, vuelve a reglas de párrafo.
- **Números que se comparan o cambian:** `font-variant-numeric: tabular-nums` (`tabular-nums` en Tailwind), alineados a la derecha, con los mismos decimales. Agrega `slashed-zero` en códigos.
- **No cambies el peso al pasar el cursor:** ensancha el texto y mueve lo de al lado. Usa color, fondo o subrayado.
- **Diseña con el texto más largo real**, y con el traducido si hay más idiomas: el alemán suele ocupar un tercio más. Deja crecer el contenedor antes de recortar, y si recortas, ofrece el texto completo sin depender del cursor.
- **Etiquetas en mayúsculas:** pocas, cortas, con `letter-spacing: 0.04em` o más, y mediante `text-transform`, para que lectores de pantalla y traductores reciban el texto normal. Mejor aún, sin mayúsculas.
- **Centrado óptico:** `text-box: trim-both cap alphabetic` quita el aire invisible sobre y bajo el texto en botones e insignias. Es Baseline desde agosto de 2026; en navegadores anteriores no hace nada, así que verifica que sin él siga aceptable.
- **Tema oscuro:** el texto claro se ve más grueso. Baja un poco el contraste, no el peso, y evita pesos bajo 400.

## Detalle

- **Titulares grandes:** `letter-spacing` de −0.01 a −0.02em. Nunca negativo en texto normal. Siempre en `em`.
- `text-wrap: balance` en títulos y `text-wrap: pretty` en párrafos. `pretty` aún no funciona en Firefox: es una mejora, no una garantía. No fuerces saltos con `<br>`.
- **Negrita y cursiva reales.** Si el peso no está cargado, el navegador lo inventa y se ve sucio. `font-synthesis: none` lo delata en desarrollo.
- **Signos correctos:** `…` y no tres puntos; `×` y no x; `−` para negativos; `–` en rangos; `°`.
- Espacio irrompible entre número y unidad (`12 kg`).
- Texto largo sin espacios (URL, códigos): `overflow-wrap: anywhere`, y `min-width: 0` en el hijo flexible.

## Español

- Comillas: «latinas» en texto cuidado, con “inglesas” dentro; o “inglesas” en interfaz. Elige una y mantenla. Nunca `"rectas"` en textos visibles.
- `¿` y `¡` siempre. Los títulos llevan mayúscula solo al inicio: "Crear cuenta nueva", no "Crear Cuenta Nueva".
- Las mayúsculas llevan tilde.
- Raya `—` para incisos y diálogos, pegada al texto que encierra.
- **Números según el país.** En Chile, `1.234,5` y `$12.990`; en México, `1,234.5`. Usa `Intl.NumberFormat("es-CL")` y `Intl.DateTimeFormat`, no reemplazos a mano.
- `lang="es"` en `<html>` (o `es-CL`): gobierna la división de palabras y la voz del lector de pantalla. Con él, `hyphens: auto` sirve en columnas angostas.

## Carga

**Con Next.js, `next/font`.** Aloja la fuente en tu dominio y genera un respaldo con métricas ajustadas, así que no hay salto.

```tsx
// app/layout.tsx
import { Figtree } from "next/font/google";
const figtree = Figtree({ subsets: ["latin"], variable: "--font-figtree" });
// <html lang="es" className={figtree.variable}>
```
```css
@theme inline { --font-sans: var(--font-figtree); }
```
- `subsets: ["latin"]` cubre español, portugués, francés y alemán. Polaco, turco o checo piden `latin-ext`.
- Fuente variable: no indiques `weight`. Estática: solo los pesos que usas.
- Define las fuentes una vez y expórtalas; cada llamada repetida crea otra copia.
- Archivo propio: `next/font/local`, con `adjustFontFallback: "Times New Roman"` si es serif.

**Sin Next:** archivos WOFF2 en tu dominio (`@fontsource-variable/*` los trae listos), `font-display: swap`, y el respaldo que imprime `fuente.py --css "Nombre"`. `font-display: optional` si importa más que nada se mueva. Precarga uno o dos archivos, con `crossorigin` aunque sean del mismo dominio.

Evita enlazar `fonts.googleapis.com`: suma una conexión y comparte la IP del visitante con un tercero, y la caché ya no se comparte entre sitios. Presupuesto razonable: 100 KB en total.

## Adaptable

- Tamaños en `rem`, nunca `px`: así se respeta el tamaño de letra que la persona eligió.
- **Fluido solo en titulares**, y siempre con un término en `rem`: `clamp(2rem, 1.25rem + 3.5vw, 4rem)`. Con `vw` solo, el texto no crece con el zoom y falla WCAG 1.4.4. Prueba también los anchos intermedios.
- En la app, tamaños fijos de la escala.
- Un componente que vive en varios anchos responde a su contenedor (`@container`), no a la ventana.
- Nunca `user-scalable=no` ni `maximum-scale=1`.

## Variables

- Conviene desde unos cuatro pesos. Con uno o dos, compara KB: la estática suele pesar menos.
- Usa las propiedades normales (`font-weight`, `font-stretch`, `font-optical-sizing: auto`). `font-variation-settings` reemplaza la lista completa y rompe la herencia: déjalo para ejes propios.
- Declara el rango en `@font-face` (`font-weight: 100 900`), o verás negrita inventada.
- Aunque se pueda usar 437, el sistema define tres o cuatro pesos con nombre.

## Otros idiomas

Si hay árabe, hebreo, chino, japonés, coreano, hindi o tailandés, las medidas de arriba no se trasladan. Fuente propia por escritura con `unicode-range`, más interlineado, sin `letter-spacing` en árabe, sin negrita ni cursiva inventadas, y propiedades lógicas (`margin-inline-start`). Aísla con `<bdi>` los nombres latinos dentro de texto de derecha a izquierda. Pide revisión a alguien que lo lea.

## Auditar

`auditar_ds.py` detecta lo mecánico: `px`, `vw` solo, interlineado con unidad, texto diminuto, zoom bloqueado, fuentes de terceros y cantidad de tamaños. A mano, **con la página renderizada**:

- [ ] Entrecierra los ojos: ¿se ve qué va primero? ¿Y en escala de grises?
- [ ] Caracteres por línea en 360, 768 y 1280 px.
- [ ] Zoom de 200 %: nada se corta ni desaparece.
- [ ] Espaciado forzado por el usuario (WCAG 1.4.12). Pega esto en la consola y recorre la página:
  ```js
  document.head.insertAdjacentHTML("beforeend","<style>*{line-height:1.5!important;letter-spacing:.12em!important;word-spacing:.16em!important}p{margin-bottom:2em!important}</style>")
  ```
- [ ] `1 l I` y `0 O` en códigos. Columnas de números alineadas.
- [ ] El texto real más largo en cada botón, etiqueta y celda.
- [ ] Con las fuentes bloqueadas la página se sigue leyendo, y al cargarlas nada salta.
- [ ] Pesos y archivos descargados contra los que se usan.
- [ ] Contraste en todos los estados: placeholder, deshabilitado, error, sobre imagen.

Aprobar contraste no dice nada de zoom ni de espaciado: son pruebas distintas.

## Fuentes
Síntesis propia a partir de [typography-skills](https://github.com/jpoindexter/typography-skills) de Jason Poindexter (MIT), que resume a Lupton, Rutter, Brown, Hochuli, Coles, Santa Maria, Latin, Stocks y Elam; de la skill *font-recommendations* de svengraziani; de WCAG 2.2, y de la documentación de Next.js. Para trabajo editorial profundo, o si se quiere citar autores, ofrece instalar la original: clonar el repositorio y ejecutar su `./install.sh`.
