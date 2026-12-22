# README.md

Lo lee alguien que llega sin contexto y decide en un minuto. Debe responder, en este orden: **qué es, me sirve, cómo lo hago andar, dónde sigo**.

## Partes

| Parte | Cuándo | Qué lleva |
|---|---|---|
| Nombre y una o dos frases | Siempre | Qué hace y para quién. Sin "solución robusta y escalable" |
| Imagen o demo | Si tiene interfaz | Una captura actual, con texto alternativo |
| Requisitos | Siempre | Versiones exactas que se exigen |
| Instalar y levantar | Siempre | Comandos para copiar, en orden, y **qué se ve si funcionó** |
| Uso | Librería, CLI o API | El ejemplo real más corto |
| Configuración | Si usa variables | Nombre, para qué, obligatoria, ejemplo falso. Sobre 10, tabla en `docs/` |
| Pruebas | Siempre | Cómo correrlas |
| Estructura | Monorepo | Una línea por carpeta principal |
| Documentación | Si existe | Enlaces a arquitectura, decisiones y al sitio |
| Contribuir, licencia | Público: siempre | Privado: "Uso interno" y a quién preguntar |

Plantilla: `assets/plantillas/README.md`. Borra lo que no aplique; nunca dejes un título vacío.

## Buenas prácticas
- **Comandos comprobados.** Un README que falla en el paso 2 pierde al lector. Córrelos en una copia limpia: `git clone . /tmp/prueba`. Los que no puedas correr, dilos en la entrega.
- **Una sola ruta feliz.** Las variantes (Windows, sin Docker) van después o en `docs/`.
- **Bloques con lenguaje** (` ```bash `), sin `$` delante, para que se puedan copiar.
- **Enlaces relativos** a archivos del repo: siguen sirviendo en ramas y copias.
- **Corto.** Pasadas unas 150 líneas, mueve secciones a `docs/`. El README es la puerta, no la casa.
- **Insignias:** máximo 3 o 4 y que digan algo vivo (CI, versión). Ninguna decorativa.
- **Un `#` y niveles en orden.** GitHub ya genera el índice; agrega uno solo si es largo.
- **Imágenes** en `docs/img/`, livianas, sin datos reales de clientes.
- **Sin secretos.** Ejemplos con valores visiblemente falsos y `.env.example` al día.
- **Idioma:** el del equipo; en proyectos abiertos a todo el mundo, inglés o ambos.
- No repitas ahí el estado del proyecto ni el changelog: enlázalos.

## Según el tipo
- **Aplicación interna:** pesa levantarla, variables, entornos y a quién llamar.
- **Librería:** pesa instalar, ejemplo mínimo, compatibilidad y versión.
- **API:** pesa autenticarse, una llamada completa con su respuesta y el enlace a OpenAPI.
- **Datos o modelos:** pesa el origen, licencia de los datos y cómo reproducir.

## Otros archivos del repo público
`LICENSE` (sin ella nadie puede usar el código legalmente), `CONTRIBUTING.md`, `SECURITY.md` con cómo avisar fallas, y `CHANGELOG.md` si hay versiones. La licencia la elige la persona, no tú.
