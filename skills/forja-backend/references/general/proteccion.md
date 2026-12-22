# Protección

Contenido: Límite de solicitudes · Plazos · Tamaños · CSRF · CORS · Cabeceras · SSRF · Cifrado y secretos

## Límite de solicitudes
**Por MAC no se puede:** esa dirección solo existe en la red local y no viaja en HTTP; el servidor ve la del último router. Lo que sí sirve:

| Identidad | Para |
|---|---|
| Usuario u organización | Todo lo autenticado. La mejor |
| Clave de API | Integraciones, según plan |
| IP (IPv6 agrupada por /64) | Antes de iniciar sesión. Una oficina o red móvil comparte una: sé generoso |
| Cuenta que se intenta | Login y recuperación, **junto con** IP |
| Dispositivo | Identificador emitido por ti, o certificado en equipos propios |

- Pieza base: `limitador` con cubo de fichas en Valkey o Redis. Un contador en memoria se multiplica por cada proceso y se borra al desplegar.
- Capas: red o CDN contra inundaciones; proxy por IP; aplicación por identidad y costo.
- **Por costo:** exportar, enviar correos o llamar a un LLM gasta más fichas que leer.
- Responde 429 con `Retry-After`.
- Si el almacén cae: rutas comunes, permitir; login, SMS y gasto, denegar (`abierto_si_falla=False`).
- **IP real:** configura el número exacto de proxies propios. Confiar en todo `X-Forwarded-For` anula el límite; no confiar en ninguno tras un proxy hace que todos compartan uno.

Puntos de partida, para ajustar con datos:

| Ruta | Ráfaga | Sostenido |
|---|---|---|
| Login, por cuenta | 5 | 1 cada 60 s |
| Login, por IP | 20 | 1 cada 5 s |
| Recuperar contraseña, por cuenta | 3 | 1 cada 10 min |
| API autenticada, por usuario | 60 | 10/s |
| Exportar o IA, por usuario | 5 | 1 cada 30 s |

Limita además la **concurrencia** de operaciones caras: diez consultas pesadas a la vez hacen más daño que cien livianas.

## Plazos
**Cortar la respuesta no detiene el trabajo.** Al vencer, el cliente recibe 503, pero la consulta puede seguir consumiendo la base. Hay que poner plazo en cada nivel, **menor cuanto más adentro**:

| Nivel | Ejemplo |
|---|---|
| Balanceador o proxy | 30 s |
| Solicitud en la app | 15 s |
| Llamada HTTP saliente | 5 s total, 2 s para conectar |
| Sentencia en la base | 5 s (`statement_timeout`) |
| Espera por conexión del pool | 2 s |
| Valkey | 0,5 s |

Qué corta de verdad cada entorno:

| | Al vencer |
|---|---|
| FastAPI con `async def` | Se cancela en el siguiente `await` |
| FastAPI con `def`, Flask, Django síncronos | El hilo **sigue**. Dependen del plazo en base y clientes. En Gunicorn, `--timeout` mata el proceso solo con trabajadores `sync`; con hilos vigila que el proceso responda, no cada solicitud |
| Node | El código sigue, salvo que reciba y respete un `AbortSignal` |

En Node, `server.requestTimeout` limita **recibir** la solicitud, no procesarla. Lo que tarda por naturaleza va a una cola. Las rutas de streaming llevan plazo de inactividad, no total.

**Reintentos:** solo errores transitorios y operaciones idempotentes; 2–3 intentos, espera creciente con azar, dentro del plazo restante. En **un** solo nivel: tres capas con tres reintentos son 27 llamadas. Corte de circuito ante un tercero caído.

## Tamaños
Cuerpo 1 MB por defecto, más solo en rutas concretas y también en el proxy. Cuenta los bytes recibidos: `Content-Length` puede faltar. Límites de profundidad, elementos, parámetros y archivos.

## CSRF
Obligatorio si la credencial viaja sola (cookies, Basic, certificado). No hace falta con `Authorization: Bearer` puesto por código.
- Usa la del framework si la trae: Django, Flask-WTF.
- Si no: comprobación de origen, en las piezas base. Rechaza escrituras con `Sec-Fetch-Site: cross-site`, y compara `Origin` cuando falta. OWASP la admite hoy como alternativa al token, con esa segunda comprobación.
- `SameSite` ayuda y no basta: un subdominio comprometido es "mismo sitio". Por eso solo `same-origin` pasa sin lista.
- El login también se protege. `csurf` está archivado.

## CORS
**No protege tu API:** relaja una regla del navegador. No detiene a `curl` ni reemplaza la autorización. Lista exacta de orígenes; nunca reflejar cualquiera, y menos con credenciales. Compara el origen completo: `endsWith("acme.com")` admite `malacme.com`. Si web y API comparten origen, no lo actives.

## Cabeceras
`Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, y CSP: `default-src 'none'; frame-ancestors 'none'` en una API JSON. Si sirve HTML, CSP con *nonce*, sin `unsafe-inline`. Valida `Host`.

## SSRF
Si el servidor abre una URL que escribió el usuario (webhooks, importar, vista previa), puede llegar a tu red interna o a las credenciales de la nube.
- Lista de destinos permitidos siempre que sea posible.
- Si no: solo `https`, resuelve el nombre, rechaza direcciones privadas, locales y de metadatos (v4 y v6), y **conecta a la IP ya comprobada**, para que no cambie entre ambas consultas. Sin redirecciones, o validando cada una. Límite de tamaño y tiempo.
- Mejor aún: que esas llamadas salgan de una red sin acceso interno.

## Cifrado y secretos
- **Tránsito:** TLS 1.2 o superior, 1.3 preferido, también hacia base, caché y colas, **verificando el certificado**.
- **Campos sensibles:** AES-256-GCM o ChaCha20-Poly1305 con librería de alto nivel (`cryptography`, `node:crypto`, Tink). *Nonce* único por cifrado; asocia el ID de la fila para que nadie intercambie valores. Guarda la versión de la clave.
- **Claves:** en KMS o Vault, con cifrado de sobre: una clave maestra cifra las de datos. Una clave junto a los datos no protege.
- Buscar sobre un campo cifrado: columna aparte con HMAC y clave propia. Revela igualdad.
- **Integridad:** HMAC-SHA256, comparado en tiempo constante (`hmac.compare_digest`, `crypto.timingSafeEqual`).
- **Azar:** `secrets` o `crypto.randomBytes`. Nunca `random` ni `Math.random`.
- **Secretos:** gestor, permisos mínimos, rotación ensayada con dos valores vigentes, distintos por entorno. Escáner en CI y antes del commit. Uno que tocó Git se rota.
- Codificar en base64 no es cifrar.

## Inyección
Consultas parametrizadas; procesos sin shell y con lista de argumentos; plantillas sin texto del usuario como plantilla; `pickle` y `yaml.load`, nunca con datos externos; en MongoDB, exige texto donde esperas texto.
