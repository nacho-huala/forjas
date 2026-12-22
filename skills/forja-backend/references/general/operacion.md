# Operación y pruebas

## Registros
JSON a la salida estándar, con identificador de solicitud, usuario y organización **por ID**, ruta, estado y duración. El identificador sigue hasta la base, las colas y los terceros. Sin contraseñas, tokens, cookies, cuerpos completos ni datos personales: filtra por lista en el propio registrador. Limpia saltos de línea en texto del usuario.

## Métricas y trazas
**OpenTelemetry**, para no atarte a un proveedor. Mínimo: tasa, errores y duración (p50, p95, p99) por ruta **plantilla**, no por URL; pool en uso; antigüedad de colas; llamadas externas; retraso del event loop en Node. Nunca el ID de usuario como etiqueta de métrica.

Alerta por síntomas que nota el usuario, con enlace a qué hacer.

## Salud
- **Viva:** el proceso responde. **Sin** revisar dependencias: si la base cae, reiniciar todo empeora el problema.
- **Lista:** puede atender. Comprueba lo imprescindible, con plazo corto.

## Cierre ordenado
Al recibir `SIGTERM`: dejar de estar lista, no aceptar más, terminar lo que está en curso, cerrar pools y salir antes del plazo del orquestador. Los trabajadores terminan o devuelven su tarea. En contenedores, que el proceso reciba la señal: `exec` o un *init*, no una shell intermedia ni `npm start`.

## Contenedor
Imagen mínima con versión fijada, varias etapas, usuario sin privilegios, sistema de archivos de solo lectura, límites de memoria y CPU, sin secretos en capas ni argumentos.

## Dependencias
- Archivo de bloqueo y **instalación estricta**: `npm ci`, `uv sync --frozen`, `pip install --require-hashes`.
- Actualizaciones automáticas en cambios pequeños, con espera de unos días para versiones recién publicadas: los paquetes maliciosos suelen detectarse pronto.
- Scripts de instalación de npm desactivados salvo los necesarios.
- Antes de agregar una: ¿última versión?, ¿quién la mantiene?, ¿se reemplaza con diez líneas?
- Análisis de vulnerabilidades y de secretos en CI. Acciones de CI fijadas por hash y con permisos mínimos.

## Despliegue
Migración compatible → despliegue gradual → vigilar → contraer. Vuelta atrás ensayada. Funciones nuevas tras un interruptor, con fecha de retiro.

## Pruebas
| Nivel | Qué |
|---|---|
| Unidad | Reglas de negocio, sin HTTP ni base |
| Integración | **La mayoría:** endpoint, base y cola reales en contenedores |
| Contrato | OpenAPI sin cambios incompatibles; respuestas de terceros simuladas con su forma real |
| Extremo a extremo | Pocos flujos críticos |

No simules lo que intentas comprobar: una prueba con la base simulada no detecta la restricción que falta. Cubre **rechazos**: sin permiso, repetida, simultánea, dependencia lenta o caída. Carga con un perfil realista antes de un lanzamiento.
