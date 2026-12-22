# Autenticación

Contenido: Elegir · Contraseñas · Sesión en cookie · JWT · Refresco · OAuth y OIDC · SSO · Claves de API · Flujos sensibles

## Elegir
| Cliente | Mecanismo |
|---|---|
| Navegador, tu propia web | **Sesión opaca en cookie `HttpOnly`** |
| Navegador con OAuth de terceros o API en otro dominio | BFF: el servidor guarda los tokens; el navegador, solo la cookie |
| Móvil nativo | OIDC con PKCE en el navegador del sistema; tokens en Keychain o Keystore |
| Servicio a servicio | *Client credentials*, mTLS o identidad de la nube |

**JWT no es más seguro ni más moderno que una sesión.** Sirve para que un servicio verifique identidad **sin consultar a otro**. El precio: vale hasta que vence, aunque hayas bloqueado al usuario. Con una sola aplicación y una base, la sesión opaca es más simple y se revoca al instante.

El RFC 10017 (agosto de 2026) recomienda con fuerza el patrón BFF para aplicaciones de navegador empresariales, sensibles o con datos personales.

Considera delegar: proveedor de identidad (Keycloak, authentik, ZITADEL, o administrado) o librería completa (django-allauth, Better Auth). Mantener cuentas propias incluye recuperación, segundo factor, detección de abuso y soporte.

## Contraseñas
- **Argon2id**, mínimo OWASP: 19 MiB, 2 iteraciones, paralelismo 1; sube hasta 200–500 ms en tu servidor. Alternativa: scrypt. bcrypt solo en sistemas existentes, con costo 10 o más y **máximo 72 bytes**. PBKDF2-SHA256 con 600.000 si se exige FIPS.
- Librerías: `argon2-cffi` o `pwdlib` en Python; `argon2` en Node. El cálculo ocupa CPU y memoria: **fuera del event loop** en FastAPI, y con límite de solicitudes.
- Rehash al iniciar sesión si cambian los parámetros.
- Largo mínimo 12 (8 con segundo factor), máximo 128 o más. Sin reglas de símbolos ni cambio periódico. Rechaza las filtradas (Have I Been Pwned permite consultar sin enviar la contraseña).
- **Passkeys** (WebAuthn) como opción preferente, con librería mantenida. TOTP como segundo factor; SMS, el último recurso.
- Mismo mensaje y **mismo tiempo** exista o no la cuenta: verifica contra un hash falso si no existe.
- Límites por cuenta **y** por IP. No bloquees la cuenta por intentos fallidos: permite dejar fuera a cualquiera. Mejor demora creciente, segundo factor o desafío.

## Sesión en cookie
```
Set-Cookie: __Host-sesion=<256 bits aleatorios>; Path=/; Secure; HttpOnly; SameSite=Lax
```
- `__Host-` obliga a `Secure`, `Path=/` y sin `Domain`: un subdominio no puede plantarla. Exige HTTPS; en desarrollo sobre `http://localhost` algunos navegadores la rechazan, así que usa otro nombre **solo** ahí.
- `SameSite=Strict` si no importa que un enlace externo llegue sin sesión. `None` solo para uso incrustado real.
- En el servidor se guarda el **hash** del identificador, con usuario, creación, último uso, vencimiento por inactividad y absoluto.
- **Identificador nuevo** al iniciar sesión y al elevar privilegios (fijación de sesión).
- Cerrar sesión la borra en el servidor, no solo la cookie. Ofrece la lista de dispositivos y "cerrar todas".
- Las cookies viajan solas: **CSRF es obligatorio** (`proteccion.md`).
- Flask y otros guardan por defecto la sesión **firmada en la cookie**: se puede leer, y no se puede revocar.

## JWT, si lo usas
- **Vida corta:** 5–15 minutos. Pieza base: `jwt_acceso`.
- Verifica siempre: algoritmo **fijado en el servidor**, firma, `iss`, `aud`, `exp`, y tipo (`typ: at+jwt`), para que un token de identidad no sirva como acceso.
- **Asimétrico** (EdDSA o ES256) cuando verifica alguien distinto de quien emite: con HS256, quien verifica también puede fabricar. HS256 solo dentro de un servicio, con 256 bits aleatorios.
- `kid` y JWKS para rotar claves: publica la nueva, espera, firma con ella, retira la anterior cuando venzan sus tokens. El `kid` se busca en una lista; nunca es una ruta ni una URL.
- El contenido **se lee sin clave**: solo identificadores. Los roles dentro quedan desactualizados; en operaciones sensibles consulta la base.
- **En navegador, no en `localStorage`:** cualquier script lo lee. Cookie `HttpOnly`, con lo que vuelve a hacer falta CSRF.
- Revocar antes del vencimiento: compara `sid` con sesiones revocadas en Valkey durante la vida del token. Si lo haces en cada solicitud para todo, querías una sesión.

## Refresco
Pieza base: `refresco` más `esquema.sql`. Opaco y aleatorio; en la base, solo su hash. **De un solo uso**: cada uso entrega otro. Si aparece uno ya gastado, alguien lo copió: se revoca la sesión completa. Una gracia de segundos evita castigar a dos pestañas simultáneas. El límite absoluto no se extiende al rotar.

En cookie: `HttpOnly`, `SameSite=Strict`, `Path` limitado a la ruta de refresco (no admite `__Host-`, usa `__Secure-`). Renueva una sola vez a la vez en el cliente.

**La revocación por reutilización debe confirmarse en la base aunque la solicitud termine en 401.** Si el framework revierte la transacción ante un error, se pierde.

## OAuth 2 y OpenID Connect
OAuth autoriza acceso a una API; **OIDC** identifica personas. Para "Entrar con…" necesitas OIDC. Base: RFC 9700.

- **Authorization Code con PKCE (S256)** en todos los clientes. No uses *implicit* ni el envío de la contraseña del usuario (*password grant*).
- `state` y `nonce` por intento, atados a la sesión del navegador y de un solo uso. URI de retorno exacta, sin comodines. Destino posterior al login desde una lista: una redirección abierta filtra códigos.
- Valida el `id_token`: firma, `iss`, `aud`, `exp`, `nonce`. Con varios proveedores, comprueba cuál respondió.
- **La cuenta se identifica por `(iss, sub)`, nunca por correo.** Vincular automáticamente por correo permite apropiarse de cuentas. Vincula solo con sesión iniciada, o si el proveedor es autoridad de ese dominio y lo declara verificado.
- Pide los alcances mínimos. Guarda cifrados los tokens de terceros.
- Librerías: Authlib o django-allauth; `openid-client` en Node. `arctic` quedó sin soporte.

## SSO empresarial
- **OIDC primero.** SAML acumula fallas graves de verificación de firmas, también en 2025 y 2026. Si el cliente lo exige, usa un intermediario (Keycloak, authentik u otro) que hable SAML con él y OIDC contigo, y **mantenlo actualizado**: los intermediarios también tuvieron fallas.
- Si integras SAML directo: librería mantenida, aserción firmada obligatoria, certificado fijado, destinatario, audiencia, vencimiento e identificador de un solo uso.
- Cada organización, su conexión. Verifica que **controla el dominio** antes de enrutar su correo, y que un proveedor solo afirme usuarios de su organización.
- Permite obligar SSO y desactivar contraseñas, con una cuenta de emergencia protegida.
- **Bajas:** iniciar sesión por SSO no avisa cuando despiden a alguien. SCIM, sesiones cortas o cierre por *back-channel*.
- Mapea grupos del proveedor a roles tuyos con una tabla explícita; un grupo desconocido no da permisos.

## Claves de API
Prefijo reconocible y 256 bits: `acme_live_…`. Se muestra una vez; se guarda su hash. Con alcances, vencimiento, último uso, límite propio y rotación con dos claves vigentes. En cabecera, nunca en la URL. Para máquinas, no para navegadores.

## Flujos sensibles
- **Recuperar contraseña:** token aleatorio de un uso, 15–60 minutos, guardado como hash; al usarlo, revoca las sesiones. Respuesta idéntica exista o no la cuenta. El enlace usa un dominio de la configuración, no de `Host`.
- **Cambiar correo o contraseña, segundo factor, pagos:** exige autenticación reciente. Avisa al correo anterior.
- **Alta por correo:** la cuenta no obtiene nada hasta verificar.
- Registra inicios, fallos, cambios y revocaciones, sin contraseñas ni tokens.
