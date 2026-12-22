# Arquitectura

## Estructura
**Monolito modular por dominio** como punto de partida: `pedidos/`, `pagos/`, `usuarios/`, no `controladores/`, `modelos/`, `servicios/`. Un cambio de negocio toca una carpeta.

Dentro de cada módulo, tres responsabilidades:

| Capa | Hace | No hace |
|---|---|---|
| Borde (ruta, controlador) | Traduce HTTP: valida, autentica, llama, responde | Reglas de negocio, SQL |
| Servicio | Regla de negocio, permiso por objeto, **abre la transacción** | Conocer `Request`, códigos HTTP |
| Datos (repositorio o consultas) | Leer y escribir | Confirmar transacciones por su cuenta |

- Un módulo usa a otro por su servicio público, no por sus tablas.
- El repositorio genérico que solo reenvía llamadas al ORM no aporta. Crea uno cuando concentre consultas reales.
- La abstracción se gana con el segundo caso, no con el primero.

**Microservicios** solo ante necesidad concreta: equipos que se estorban al desplegar, escalado muy distinto, aislamiento obligatorio. Se pagan con red, consistencia eventual y operación. Un *worker* aparte del mismo código no es un microservicio, y suele bastar.

## Configuración
- Del entorno, leída y **validada una vez al arrancar**. Si falta algo, el proceso no parte: mejor en el despliegue que a las tres de la mañana.
- Sin valores por defecto inseguros: `DEBUG=false`, y ningún `SECRET_KEY` de respaldo.
- Un objeto tipado; nada de `os.environ` o `process.env` repartidos.

## Errores
- El servicio lanza errores de dominio (`PedidoYaPagado`); un solo manejador los convierte en HTTP.
- Formato único: `application/problem+json` (RFC 9457) con `type`, `title`, `status`, un código estable para programas y el identificador de solicitud.
- Al cliente, qué puede hacer. Al registro, la causa completa. Nunca trazas, SQL ni nombres internos en la respuesta.
- No captures lo que no sabes manejar. `except Exception: pass` esconde la caída.

| Código | Cuándo |
|---|---|
| 400 / 422 | Mal formado / bien formado pero inválido. Elige y sé constante |
| 401 / 403 | No sé quién eres / sé quién eres y no puedes |
| 404 | No existe, **o no debes saber que existe** |
| 409 | Conflicto de estado o versión |
| 429 / 503 | Demasiadas solicitudes / no disponible, ambos con `Retry-After` |

## Dependencias externas
Cada servicio de terceros detrás de un adaptador propio con: plazo, reintentos solo si es idempotente, corte de circuito si su caída arrastra a la tuya, y un doble para pruebas. Decide qué ocurre si no responde: fallar, degradar o encolar.
