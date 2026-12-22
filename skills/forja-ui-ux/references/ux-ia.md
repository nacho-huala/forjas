# Interfaces con IA

Para productos con chat, generación, agentes o funciones de IA dentro de una pantalla. Suma a `ux.md`; no lo reemplaza.

Antes de dibujar, responde: ¿sobre qué actúa?, ¿qué puede cambiar, enviar, gastar o borrar?, ¿qué pasa si se equivoca?, ¿cómo lo nota y lo corrige la persona?

## Empezar

Una caja vacía traslada el trabajo a quien no sabe qué pedir.
- De 3 a 5 sugerencias concretas ligadas a lo que hay en pantalla ("Resume las alertas de esta semana"), no "Pregúntame lo que quieras".
- Plantillas con espacios para rellenar en tareas repetidas.
- Ofrece la IA donde ya hay material: sobre un documento o una selección.

## Pedir

| Necesidad | Patrón |
|---|---|
| Explorar | Entrada abierta |
| Repetir algo con estructura | Formulario o plantilla |
| Cambiar una parte | Acción sobre lo seleccionado |
| Completar muchos registros | Muestra de 2 o 3, aprobar, luego el resto |
| Otra versión | Regenerar, conservando las anteriores |

Muestra siempre el **alcance**: qué archivo, selección o fuentes usará. Nunca reemplaces texto escrito por una persona sin mostrar la diferencia.

## Mientras trabaja

- Texto a medida que llega. En procesos largos, los pasos en curso, no una rueda.
- Detener siempre a mano, y conservar lo ya hecho.
- El scroll no arrastra a quien está leyendo más arriba.
- Anuncia el inicio y el final al lector de pantalla, no cada palabra.

## Mantener el control

| Riesgo de la acción | Control |
|---|---|
| Bajo y reversible | Hacer, avisar y poder deshacer |
| Cuesta dinero o tiempo | Estimación antes de empezar |
| Pública, irreversible, o envía algo a terceros | Vista previa exacta y aprobación |
| Varios pasos | Plan editable antes, registro después |

Aprobar cada detalle también falla: la gente acepta sin leer. Agrupa lo menor y reserva la pausa para lo que importa. La aprobación se valida en el servidor, no solo en la pantalla.

## Confiar en la medida justa

- Se nota qué es IA y qué escribió una persona. Nunca se hace pasar por humana.
- Afirmaciones con cita al pasaje exacto. Si no hay fuente, lo dice.
- La advertencia va junto a la decisión y es específica: "Revisa las fechas". Un "puede cometer errores" al pie no se lee.
- Estado visible: modelo, modo, fuentes conectadas y memoria. Cada uno se puede cambiar o apagar.
- Permisos separados para guardar, entrenar y compartir. Por defecto, el más privado.
- Lo que viene de correos, webs o archivos conectados no es de confianza: puede traer instrucciones ocultas. La interfaz muestra qué fuente motivó cada acción.
- Error honesto: "No encontré ese contrato en las 3 carpetas conectadas", con salida.
- Pulgares o motivo de rechazo, solo si alguien los va a leer.

## Identidad

Nombre, color e icono que digan qué hace, sin prometer una persona. Un solo tratamiento en todo el producto. El brillo morado y las estrellas ya no distinguen nada.

## Componentes
affectUI y BoardUI traen chat, llamadas a herramientas, aprobaciones y trazas (`librerias.md`). Si el proyecto es shadcn, revisa AI Elements. Reescribe todo con tus tokens.

*Síntesis propia; taxonomía inspirada en las skills de IA de Tommy Jepsen.*
