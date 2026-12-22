# Visualización de datos

Solo **Highcharts** o **EvilCharts**, y uno por proyecto: dos motores duplican peso, tooltips y temas. Los gráficos incluidos en Astryx, BoardUI, Arc, beUI o Bencho no se usan.

## Elegir

| | Highcharts | EvilCharts |
|---|---|---|
| Licencia | **Comercial de pago**; gratis para uso personal o educativo no comercial | MIT |
| Motor | Propio | Recharts o Apache ECharts |
| Forma | Paquete npm | Código copiado con la CLI de shadcn |
| Fuerte en | Muchos tipos, series financieras, mapas, Gantt, grandes volúmenes, exportación, accesibilidad | Estética lista para shadcn, dashboards de producto |
| Requiere | React 18 o superior | shadcn/ui y Tailwind |

Pregunta por la licencia antes de instalar Highcharts en un proyecto comercial, de cliente o interno de empresa. Sin licencia ni presupuesto, EvilCharts. Sin shadcn ni Tailwind, Highcharts, o plantea al usuario el costo de añadirlos.

Importar `recharts` o `echarts` **a través de** EvilCharts está bien; usarlos directamente en una pantalla, no.

## Integrar en el sistema

Las pantallas importan desde `design_system/charts`, nunca del motor. Así el tema, los estados y la accesibilidad se resuelven una vez.

### Highcharts
```bash
npm install @highcharts/react highcharts
node node_modules/@highcharts/react/scripts/highcharts-react-skill   # opcional: su skill oficial, en .claude/skills
```
`highcharts-react-official` es el paquete anterior: no lo uses en código nuevo.

1. Copia `assets/charts/highcharts-theme.css` y ajusta los nombres de la derecha a tus tokens. Highcharts toma sus colores de variables CSS, así que el tema oscuro funciona sin volver a dibujar.
2. Copia `assets/charts/chart-frame.tsx`. Usa `injectCSS: false`, necesario para que Highcharts no inyecte su paleta por encima de la tuya.
3. Usa componentes dedicados: `import { ColumnSeries } from "@highcharts/react/series/Column"`.
4. Los archivos con gráficos llevan `"use client"`. Haz el fetch en el Server Component y pasa los datos serializados.
5. Las series van como hijas directas del gráfico, no dentro de ejes ni de un componente intermedio: la librería no las encontraría.

6. Los textos que Highcharts genera ("Values", descripciones para lectores de pantalla) vienen en inglés. Tradúcelos una vez con `lang` en las opciones globales, y define siempre el título de cada eje.

### EvilCharts
```bash
npx shadcn@latest add @evilcharts/<componente>
```
Nombres de ejemplo: `echarts-bar-chart`, `echarts-area-chart`, `echarts-sankey-chart`, `echarts-heatmap-chart`. Consulta https://evilcharts.com/docs para el resto y elige un solo proveedor, Recharts o ECharts. Mapea sus colores a `--chart-n`. Usa las variantes decoradas (patrones, brillos) solo si ayudan a distinguir datos.

## Diseño

- **Empieza por la pregunta.** Tendencia: línea. Comparar categorías: barras, horizontales si las etiquetas son largas. Parte de un todo: barra apilada, o dona con cinco partes como máximo. Relación: dispersión. Un solo número: una cifra grande, sin gráfico.
- **Color con función.** Categórico para identidades, secuencial para magnitud, divergente para desvíos desde un centro. La misma entidad conserva su color en toda la app. Más de seis categorías: agrupa en "Otros" o divide en gráficos pequeños.
- **Los colores de estado** (éxito, peligro) no se usan como series.
- **Contraste:** 3:1 entre cada serie y el fondo, en ambos temas. No dependas solo del color: etiqueta directa, trazo o patrón.
- **Menos tinta:** rejilla tenue, sin bordes ni 3D, etiqueta directa antes que leyenda. Las barras parten de cero. Evita el doble eje Y.
- **Formato:** `Intl.NumberFormat` con la configuración regional del usuario, cifras tabulares, unidades visibles.
- **Estados:** carga (skeleton con la forma del gráfico), vacío con explicación, error con reintento, y dato parcial señalado. Todos dentro del marco común, para que la altura no salte.
- **Accesibilidad:** título, resumen en texto con la conclusión, navegación por teclado y tabla alternativa cuando el dato importa.
- **Movimiento:** una animación breve al entrar, ninguna con movimiento reducido.

Si hay otra skill de visualización disponible (`dataviz`), sirve para elegir forma y validar paletas; el motor sigue siendo uno de estos dos.

## Al auditar

Un gráfico hecho con otra librería se registra como brecha y se migra con su propio ID. Compara valores, escalas, formato y tooltips antes de borrar el anterior.
