# Lo que cada forja entrega a la siguiente

Si algo de la columna "Entrega" falta, la fase no está cerrada. La siguiente forja lo lee del repo, no de la conversación.

| Forja | Necesita | Entrega |
|---|---|---|
| `forja-docs` (iniciar) | `docs/BRIEF.md` | `README.md`, `CLAUDE.md`, `docs/flujos/*.md` planeados, `memory/STATE.md` |
| `forja-db` | Brief, flujos, volúmenes | Migraciones aplicables, `docs/db/esquema.dbml` y `grupos.dbml`, decisión de motor y modelo, qué garantiza la base (únicos, restricciones) |
| `forja-backend` | Lo anterior, quién entra y con qué | API en marcha, contrato (OpenAPI o tipos), decisión de autenticación, formato de errores, `.env.example`, cómo levantarla con datos de prueba |
| `forja-ui-ux` | Brief, flujos, referencias, contrato de la API | Tokens, componentes, `DESIGN.md`, vitrina, cómo se muestran error, carga y vacío |
| `forja-deploy` | Brief, motor, volumen, piezas que corren, quién lo usa | `docs/DESPLIEGUE.md` con opción elegida, costo en CLP y USD con fecha, cómo salir y volver atrás |
| `forja-docs` (cierre) | Todo lo anterior | Documentos al día, checkpoint, sitio si existe |

## Dónde suelen desencajar
Revísalo antes del primer recorrido. Es barato ahora.

- **Nombres.** La misma cosa se llama igual en la base, la API y la pantalla, o hay una traducción escrita en un solo lugar.
- **Fechas.** UTC en la base y la API; zona horaria solo al mostrar.
- **Dinero.** Entero en la unidad mínima, o decimal. Nunca `float`. La moneda viaja con el monto.
- **Estados.** Una sola lista de valores posibles, compartida. La pantalla sabe qué hacer con uno desconocido.
- **Errores.** La interfaz sabe qué campo falló: el backend lo dice de forma estructurada.
- **Permisos.** Los decide el servidor. La pantalla solo esconde lo que no corresponde, como cortesía.
- **Listas.** Paginación, orden y filtros con la misma forma en todas, y con índice que los sostenga.
- **Sesión.** Cookie o token, decidido antes de construir la pantalla de ingreso.
- **Tipos.** Los de la interfaz se generan del contrato de la API, no se copian a mano.

## Si dos forjas se contradicen
Lo que pidió el usuario → seguridad e integridad de los datos → accesibilidad → decisión ya registrada → la forja dueña de esa capa. Si cambia el resultado, dilo.
