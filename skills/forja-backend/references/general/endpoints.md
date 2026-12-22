# Endpoints

## Contrato
- Recursos en plural, verbos en el método. Una acción que no encaja se nombra: `POST /pedidos/{id}/anulacion`.
- `GET` nunca modifica. `PUT` y `DELETE` son idempotentes.
- **OpenAPI** como contrato, generado desde los esquemas y comparado en CI para detectar cambios incompatibles.
- **Versionado:** agregar campos opcionales no lo necesita. Lo incompatible va en `/v2`, con fecha de retiro comunicada y medición de quién usa la anterior.
- Fechas ISO 8601 con zona. Dinero como texto decimal o entero en unidad mínima, con moneda. Enteros de 64 bits como texto: JavaScript pierde precisión sobre 2^53.

## Validación
- Esquema para cuerpo, ruta, consulta y cabeceras. **Rechaza campos desconocidos** en las escrituras, y nunca pases el cuerpo completo al ORM: así alguien se asigna `rol=admin`.
- Límites en todo: longitud, rango, cantidad de elementos, profundidad.
- **Forma** en el borde, **reglas de negocio** en el servicio, **unicidad** en la base. "Consultar si existe e insertar" falla con dos solicitudes simultáneas.
- Esquemas distintos para crear, actualizar y responder.
- En actualización parcial, distingue "no enviado" de `null`.
- Validar no es sanear: el texto se escapa al mostrarlo, según el destino.
- Cuidado con expresiones regulares propias sobre texto largo: algunas tardan minutos.

## Listas
Límite máximo impuesto por el servidor. Cursor opaco con orden estable, en vez de `OFFSET` profundo. Filtros y orden desde una lista permitida; nunca nombres de columna del cliente. El total exacto, solo si alguien lo usa.

## Idempotencia
Para crear, pagar o enviar: cabecera `Idempotency-Key`, tabla `idempotencia` de `esquema.sql`.
1. Inserta la clave con la huella de la solicitud. La clave primaria decide quién gana.
2. Si existe con la misma huella: devuelve la respuesta guardada, o 409 si sigue en proceso.
3. Si la huella difiere: 422.
4. Guarda la respuesta en la misma transacción que el efecto. Vencen a las 24–72 h.

Una fila en proceso de un servidor caído debe poder retomarse tras un tiempo. Al llamar a un proveedor de pagos, envíale una clave derivada de la tuya.

**Ediciones simultáneas:** `ETag` con `If-Match`, o campo `version`; 412 o 409 si cambió.

## Operaciones largas
Más de unos segundos: `202 Accepted` con `Location` a un recurso de estado. El cliente consulta, recibe un evento o un webhook. No alargues los plazos del proxy.

## Archivos
- Directo al almacenamiento con URL firmada de corta duración, tamaño y tipo acotados. Los bytes no pasan por la API.
- Verifica el contenido real, no la extensión ni el `Content-Type`. Genera tú el nombre. Antivirus si otros lo descargarán.
- Sirve desde otro dominio, con `Content-Disposition: attachment` si no es de confianza. SVG y HTML ejecutan código.
- Al descomprimir o procesar imágenes: límite de tamaño final, y rutas que no escapen de la carpeta.

## Webhooks
**Recibir:** verifica la firma sobre el **cuerpo crudo**, en tiempo constante, y la antigüedad (cinco minutos). Guarda el identificador del evento, responde 2xx de inmediato y procesa en una cola. Llegan repetidos y desordenados: ante la duda, consulta el estado al proveedor.

**Enviar:** firma con marca de tiempo, reintentos con espera creciente, registro visible para el cliente, y protección contra SSRF (`proteccion.md`), porque la URL la escribe él.

## Tiempo real
- **SSE** para enviar del servidor al navegador, incluidas respuestas de un LLM: simple, con reconexión propia.
- **WebSocket** si ambos hablan. Autentica al conectar, comprueba `Origin` (CORS no aplica), revisa permisos por mensaje, limita tamaño y frecuencia, y cierra cuando la sesión se revoca.
- Con varios procesos hace falta un canal común, como Valkey Pub/Sub. Desactiva el almacenamiento intermedio del proxy en esas rutas.

## Rendimiento
Comprime texto, no secretos junto a datos del atacante. `Cache-Control: no-store` por defecto en respuestas privadas; `ETag` en lecturas repetidas. Consultas independientes en paralelo, con límite.
