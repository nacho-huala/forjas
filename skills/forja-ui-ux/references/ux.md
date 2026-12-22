# UX: que se entienda y se pueda terminar la tarea

`reglas-de-oro.md` cubre comportamiento fino. Esto cubre lo que viene antes: si la persona entiende dónde está, qué puede hacer y cómo recuperarse.

Contenido: Revisar una pantalla o flujo · Diez heurísticas · Carga mental · Formularios · Respuesta y errores · Navegación · Datos y listas · Capas · Textos · Convencer sin engañar · Oficio visual · Mapas · Cuando no se sabe el problema · Fuentes

## Revisar una pantalla o flujo

1. **Nombra la tarea y a quien la hace.** "Una encargada registra 40 lecturas desde el celular, con sol". Sin eso, toda opinión vale igual. Si no se sabe, pregúntalo: es la única pregunta imprescindible.
2. **Recorre el flujo entero**, con teclado y a 360 px. Incluye lo que casi nunca se dibuja: vacío, cargando, error, sin permiso, un solo dato, mil datos, textos largos, volver atrás, recargar a la mitad.
3. **Cinco pruebas rápidas:**
   - *Ojos entrecerrados:* ¿lo primero que se ve es lo que hay que hacer?
   - *Tres segundos:* ¿alguien nuevo sabría qué hacer?
   - *Quitar:* si borro este elemento, ¿se pierde algo?
   - *Memoria:* ¿hay que recordar algo de otra pantalla?
   - *Teléfono:* ¿se podría describir la pantalla por teléfono?
4. **Informa de 3 a 5 problemas, por impacto.** Cada uno con lugar, a quién afecta, por qué y el cambio concreto. Omite lo que está bien. En Pulir pasan a `DSP-xx`.

Desde una imagen se juzga contraste, jerarquía, etiquetas y textos. No se puede afirmar nada sobre teclado, lector de pantalla ni cumplimiento de WCAG: dilo como "por comprobar".

**Gravedad:** *crítico* impide terminar o causa daño; *alto* confunde o hace fallar seguido; *medio* demora; *bajo* es acabado.

## Diez heurísticas (Nielsen)

| Pregunta | Falla típica |
|---|---|
| ¿Se sabe qué está pasando? | Botón sin respuesta; guardado silencioso |
| ¿Habla como quien lo usa? | Nombres de tablas o de equipos internos en el menú |
| ¿Se puede salir y deshacer? | Asistente sin "Atrás"; diálogo que atrapa |
| ¿Lo igual se comporta igual? | "Guardar" a la derecha aquí, a la izquierda allá |
| ¿Evita el error antes que avisarlo? | Fecha escrita a mano; rango imposible permitido |
| ¿Muestra en vez de hacer recordar? | Códigos sin nombre; filtros activos ocultos |
| ¿Hay camino rápido para quien ya sabe? | Sin atajos, sin acciones en lote |
| ¿Sobra algo? | Tres botones primarios en la misma vista |
| ¿El error dice qué hacer? | "Error 500", "Campo inválido" |
| ¿La ayuda está donde se necesita? | Manual en PDF |

## Carga mental

La tarea ya cuesta; la interfaz no debe sumar.

- **Quitar:** enlaces repetidos, adornos, variaciones de estilo que no significan nada, avisos legales fuera de momento.
- **Apoyarse en lo conocido:** etiquetas que la gente usa, patrones estándar. La novedad va en el producto, no en cómo funciona un menú.
- **Hacerlo por la persona:** no pedir lo que ya se sabe, proponer un valor honesto por defecto, sumar y comparar por ella, recomendar una opción cuando son difíciles de distinguir, mostrar el paso actual.
- **Conservar la fricción útil:** confirmar lo irreversible, mostrar el costo total. Quitarla ahí es un defecto.

## Formularios

- **Etiqueta visible siempre**, encima del campo. El placeholder es un ejemplo, no una etiqueta.
- Una columna. Agrupa por tema. Pide solo lo que se usará; marca lo opcional si es minoría, o lo obligatorio si lo es.
- **Validar cuando sirve:** al salir de un campo **ya escrito**, y al enviar. No al enfocar ni con la primera letra. Excepción: reglas que se necesitan mientras se escribe, como el largo de la clave.
- **Limpiar el error apenas se corrige**, sin esperar otro envío.
- **Botón de enviar activo.** Deshabilitado no explica qué falta. Se deshabilita solo mientras envía, para no duplicar.
- **Tras un error, nada se borra** (salvo claves). El mensaje va junto al campo, unido con `aria-describedby` y `aria-invalid`. En formularios largos, además un resumen arriba que recibe el foco y enlaza a cada campo.
- **Aceptar lo que la gente escribe:** quita espacios, puntos y guiones de RUT, teléfonos y tarjetas; admite tildes, ñ, apellidos con guion o de dos letras.
- **Permitir pegar en todos los campos**, y gestores de contraseñas: `autocomplete` correcto (`email`, `current-password`, `one-time-code`).
- Teclado adecuado en móvil: `type="email"`, `inputmode="numeric"`. No uses `type="number"` para códigos o RUT.
- Avisar antes de perder cambios, solo si los hay. No volver a pedir un dato ya entregado en el mismo proceso.
- En campos donde Enter envía (chat, etiquetas), ignora el Enter mientras `event.isComposing`: con teclados japoneses o chinos ese Enter solo confirma el texto.

## Respuesta y errores

| Situación | Respuesta |
|---|---|
| Acción reversible | Hazla y ofrece **Deshacer**. Sin "¿Está seguro?" |
| Acción irreversible | Confirmación con el nombre de lo afectado y botones con verbo: "Eliminar canal" / "Conservar" |
| Éxito menor | Cambio visible en el lugar, o toast |
| **Error** | Junto a lo que falló, y permanece hasta resolverse. Nunca solo en un toast que se va |
| Espera corta | El control indica ocupado y conserva su ancho |
| Espera larga | Progreso real si se conoce, qué está haciendo, y poder cancelar o seguir en otra cosa |
| Vacío inicial | Qué aparecerá aquí y el botón para empezar |
| Sin resultados | Qué se buscó, y cómo ampliar o limpiar filtros |
| Sin permiso | Que existe, por qué no se ve y a quién pedirlo, salvo que revelarlo sea un riesgo |
| Sin conexión | Qué se conserva y qué pasará al volver |

Un mensaje de error dice qué pasó y qué hacer, con las mismas palabras de la etiqueta: "La fecha de término debe ser posterior al 3 de marzo". Sin códigos ni culpas.

Los avisos que cambian sin mover el foco se anuncian con `role="status"`; los errores urgentes, con `role="alert"`. Anuncia "3 lecturas pendientes", no "3".

## Navegación

- Siempre visible dónde estoy: ítem activo con `aria-current`, título de página, migas si hay tres niveles o más.
- **La URL guarda el estado:** filtros, pestaña, página y elemento abierto. Se puede compartir, recargar y volver.
- Atrás hace lo esperado y devuelve al mismo punto de la lista, con filtros y scroll.
- En móvil, hasta cinco destinos abajo; el resto en "Más".
- Un enlace lleva a un lugar, un botón hace algo. Los enlaces se entienden solos: nunca "clic aquí".
- Encabezados fijos: reserva su alto con `scroll-padding-top`, para que no tapen el foco ni el ancla.
- La ayuda y el contacto, en el mismo lugar en todas las páginas.

## Datos y listas

- La columna que identifica la fila va primero y queda fija al desplazarse. Números a la derecha.
- Orden, filtros y búsqueda visibles y con forma de limpiarlos. Mostrar cuántos hay.
- Selección múltiple si se repite una acción. Los cambios en lote dicen a cuántos afectan.
- En móvil: desplazamiento horizontal con la primera columna fija si se comparan filas; tarjetas si se consultan de a una.
- Paginación si hay que volver a un punto; carga continua solo para explorar.
- Virtualiza sobre unas cien filas complejas, y comprueba que buscar con teclado siga sirviendo.
- Fechas relativas para lo reciente ("hace 5 min"), con la exacta disponible y su zona horaria.

## Capas

- **Elige lo menos intrusivo:** en el lugar → popover → panel lateral → diálogo → página. Un proceso de varios pasos merece página propia.
- Un diálogo toma el foco al abrir, lo mantiene dentro, cierra con Escape y lo devuelve a quien lo abrió. Nunca un diálogo sobre otro.
- El tooltip complementa; nada indispensable vive solo ahí, porque en táctil no existe.
- Todo gesto (arrastrar, deslizar) tiene alternativa con botón.
- Áreas táctiles: 44 px en táctil, separadas 8 px. El mínimo legal de WCAG 2.2 es 24.
- Contenido que se mueve solo por más de 5 segundos se puede pausar.

## Textos

- Botones con verbo y objeto: "Guardar cambios", no "Aceptar". La acción conserva su nombre en todo el flujo.
- Lo importante primero. Frases cortas, voz activa, palabras de quien lo usa.
- Los textos se escriben al diseñar, no al final: su largo decide el diseño. Sin lorem ipsum ni "Juan Pérez".
- Un solo trato, tú o usted, en todo el producto.

## Convencer sin engañar

Para registro, activación o compra. Elige dos o tres, según dónde se cae la gente: reducir pasos; guiar por un camino único; adaptar al contexto; sugerir en el momento justo; mostrar avance; dar prueba social **real**; reconocer lo logrado.

No: urgencia o escasez falsas, casillas premarcadas, costos que aparecen al final, cancelar más difícil que contratar, culpar al rechazar ("No, prefiero perder dinero"), testimonios inventados. Si el pedido lo implica, dilo y propone la versión honesta. Varias de estas prácticas son ilegales en distintos países.

## Oficio visual

Señales de interfaz hecha sin decidir, para Forjar y para *Propuestas visuales* en Pulir:

- Todo pesa igual: mismas tarjetas, mismo ancho, todo centrado. Una cosa por vista puede ser grande.
- Degradados y brillos puestos para dar interés. Úsalos solo si son la marca.
- Borde, sombra y fondo distinto en la misma tarjeta. Elige un lenguaje: bordes para estructura, sombra para lo que flota.
- Espacio interior igual al exterior: los grupos se deshacen. Dentro de un grupo, siempre menos espacio que entre grupos.
- Emojis como iconos; familias de iconos mezcladas; trazos de distinto grosor.
- `z-index: 9999`. Usa `isolation: isolate` en el componente y una escala corta para capas globales.
- Negro y blanco puros sin decidirlo. Grises de temperaturas distintas.

## Mapas

Si el producto los usa: resumen en texto y lista de los elementos, que respete los filtros; zoom con botones y teclado; categorías con forma o icono además del color; regiones coloreadas por tasa, no por total; escalas perceptuales (Viridis), no arcoíris; agrupar puntos densos; atribución visible, que exige la licencia; y contenido de popups insertado como texto, nunca como HTML.

## Cuando no se sabe el problema

No propongas pantallas para un problema que nadie ha visto. Sugiere lo mínimo que lo aclare:

| Duda | Método |
|---|---|
| Por qué pasa | 5 entrevistas u observar a alguien trabajando |
| Si este flujo funciona | Prueba con 5 personas y tareas concretas, sin ayudarlas |
| Cuántos y dónde se caen | Analítica del embudo |
| Si el menú tiene sentido | Ordenar tarjetas; prueba de árbol |
| Cuál versión rinde más | Prueba A/B, solo con tráfico suficiente |

Lo que la gente dice y lo que hace difieren: para comportamiento, mira comportamiento. **No inventes personas, citas ni resultados de investigación.** Sin datos, trabaja con supuestos y márcalos como tales.

Para ordenar mejoras: impacto en la persona contra esfuerzo. Primero lo que ayuda mucho y cuesta poco.

## Fuentes
Síntesis propia. Ideas de [awesome-ux-skills](https://github.com/tommyjepsen/awesome-ux-skills) de Tommy Jepsen (sin licencia publicada: no se copió su texto) y de [ui-ux-pro-max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) (MIT); heurísticas de Jakob Nielsen; modelo de B. J. Fogg; WCAG 2.2.

**ui-ux-pro-max como consulta.** Trae un buscador local de estilos, paletas, pares de fuentes y pautas. Sirve para abrir opciones en la fase de dirección, no para decidir: muchas de sus recetas por rubro son las que hacen que todo se parezca. Si el usuario la tiene o la quiere, instálala y consulta con `python scripts/search.py "<tema>" --domain ux`.
