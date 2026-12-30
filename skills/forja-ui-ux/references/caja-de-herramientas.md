# Caja de herramientas: del catálogo al subconjunto

Hay 63 herramientas en `assets/herramientas.json`: bases, librerías, iconos, movimiento, gráficos, skills, MCP y utilidades de calidad. Un proyecto sano usa entre seis y doce. Este paso elige cuáles y deja escrito por qué.

Hazlo en Forjar, antes de la base de componentes, y en Pulir si el proyecto acumuló librerías que se pisan. En un cambio puntual, no.

## 1. Mira lo que ya hay
Lo instalado y funcionando tiene ventaja: cambiarlo es una migración. El script reconoce también MUI, Mantine, Ant Design, Chakra y otras, y las respeta como base.

## 2. Pregunta lo que acota
Junto con el brief, en el mismo mensaje. Estas cinco descartan más de la mitad del catálogo:

| Pregunta | Qué decide |
|---|---|
| ¿Qué es: panel, app, landing, portafolio, producto con IA o contenido? | Qué familia conviene |
| ¿Qué piezas **no comunes** necesita? Mapa, arrastrar, editor, diagrama, planilla, varios idiomas, PDF | Las librerías especializadas |
| ¿Es comercial, y se pueden pagar licencias? | Highcharts, versiones Pro, Mobbin |
| ¿Diseñan en Figma o hay una vitrina en Storybook? | Qué MCP vale la pena |
| ¿Dónde trabajas conmigo: terminal o app? | Si se pueden instalar skills y MCP |

No preguntes por librerías con nombre y apellido salvo que el usuario ya las mencione: pregunta por lo que la persona necesita hacer.

## 3. Filtra con el script
```bash
python3 <carpeta-de-esta-skill>/scripts/elegir_herramientas.py --necesidades
python3 <carpeta-de-esta-skill>/scripts/elegir_herramientas.py perfil.json <proyecto>
```
```json
{"producto": "dashboard", "necesita": ["graficos", "mapa", "revisar-navegador"],
 "comercial": true, "puede_pagar": false, "terminal": true,
 "ya_disponible": [], "no_quiere": [], "elige": []}
```
Descarta por licencia, versión de React, Tailwind, base y entorno. Entre las que quedan, prefiere lo que eligió el usuario, luego lo instalado, luego lo que cubre varias necesidades, luego lo pensado para ese producto. Topes: 3 librerías, 3 skills y 2 MCP nuevos.

Pon en `ya_disponible` las skills y MCP que veas en tu sesión: el script solo ve los paquetes del proyecto.

## 4. Aplica criterio
El script ordena; no diseña. Antes de mostrarlo revisa:
- **¿Sobra algo?** Si una necesidad aparece en una sola pantalla y se resuelve con 30 líneas, quítala.
- **¿Conviene otra base?** shadcn/ui es la opción por defecto. Para un panel denso muestra BoardUI; para una app grande sin Tailwind, Astryx. Con `"elige": ["boardui"]` se recalcula el resto.
- **¿La alternativa dice más del producto?** Para las 3 a 5 piezas que le dan carácter, enseña opciones funcionando (`librerias.md`, Catálogo por pieza).
- **Gráficos:** Highcharts o EvilCharts los elige siempre el usuario.

## 5. Muestra y espera (pausa)
Una tabla corta: necesidad, propuesta, por qué, qué cuesta. Debajo, dos o tres alternativas reales y lo que quedó fuera con su motivo. No muestres las 63.

Las skills y MCP se proponen aparte de las librerías: escriben en la configuración del agente, algunas mandan datos a terceros y todas ocupan contexto en cada conversación. Instala solo con un sí. Prefiere que un MCP quede en el proyecto y no global, y quítalo cuando deje de usarse.

## 6. Usa solo la caja
- Registra la decisión en `docs/DECISIONS.md` y la lista en el README del sistema: herramienta, para qué, versión y licencia. Guarda el `perfil.json` en `audit/ui/`.
- Lee solo las guías de lo elegido.
- Si aparece una necesidad nueva, vuelve aquí con el perfil actualizado. No instales al paso.
- En la próxima auditoría, lo que nadie usa se saca.

## Mantener el catálogo
Verificado el 2026-12-30 en npm y los repositorios. Al agregar una herramienta: comprueba que exista, su licencia, qué exige y para qué sirve que no cubra otra. Si solo repite lo que ya hay, no entra. Las fichas largas están en `librerias.md`, `animacion.md`, `graficos.md` y `skills-aliadas.md`; el JSON solo decide.
