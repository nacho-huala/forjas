"""Token de acceso corto. Requiere `pyjwt[crypto]`. Clave asimétrica: quien verifica no puede emitir."""
import time
import uuid

import jwt

ALGORITMO = "EdDSA"
DURACION_S = 600


def emitir(clave_privada, kid: str, emisor: str, audiencia: str, usuario_id: int, sesion_id: str) -> str:
    ahora = int(time.time())
    return jwt.encode(
        {"iss": emisor, "aud": audiencia, "sub": str(usuario_id), "sid": sesion_id,
         "iat": ahora, "exp": ahora + DURACION_S, "jti": str(uuid.uuid4())},
        clave_privada, algorithm=ALGORITMO, headers={"kid": kid, "typ": "at+jwt"})


def verificar(token: str, claves_publicas: dict, emisor: str, audiencia: str) -> dict:
    """Lanza jwt.InvalidTokenError si algo no cuadra. `claves_publicas` va de kid a clave."""
    cab = jwt.get_unverified_header(token)
    clave = claves_publicas.get(cab.get("kid"))
    if clave is None or str(cab.get("typ", "")).lower() != "at+jwt":
        raise jwt.InvalidTokenError("cabecera no admitida")
    # El algoritmo lo fija el servidor; nunca se toma del token.
    return jwt.decode(token, clave, algorithms=[ALGORITMO], issuer=emisor, audience=audiencia, leeway=10,
                      options={"require": ["exp", "iat", "iss", "aud", "sub", "sid"]})
