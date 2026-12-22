"""Tokens de refresco opacos, de un solo uso, con detección de reutilización.

Usa SQLAlchemy Core sobre las tablas de `esquema.sql`. Es síncrono; con AsyncSession:
    await sesion.run_sync(lambda s: rotar(s.connection(), token))
Quien llama abre la transacción y la confirma SIEMPRE, también si recibe TokenReutilizado:
si se revierte, la revocación se pierde.
"""
import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import Connection, text

GRACIA = timedelta(seconds=10)  # dos pestañas que refrescan a la vez no son un robo


class TokenInvalido(Exception):
    """401: hay que iniciar sesión."""


class RefrescoConcurrente(Exception):
    """409: otra solicitud acaba de rotar; reintentar con la cookie nueva."""


class TokenReutilizado(TokenInvalido):
    """Token ya gastado: la sesión completa quedó revocada. Registrar y avisar."""


def _hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def _emitir(con: Connection, sesion_id: uuid.UUID) -> str:
    token = secrets.token_urlsafe(32)
    con.execute(text("INSERT INTO tokens_refresco (hash, sesion_id) VALUES (:h, :s)"),
                {"h": _hash(token), "s": sesion_id})
    return token


def abrir(con: Connection, usuario_id: int, duracion: timedelta = timedelta(days=30)) -> tuple[uuid.UUID, str]:
    sesion_id = uuid.uuid4()
    con.execute(text("INSERT INTO sesiones (id, usuario_id, expira_en) VALUES (:i, :u, :e)"),
                {"i": sesion_id, "u": usuario_id, "e": datetime.now(timezone.utc) + duracion})
    return sesion_id, _emitir(con, sesion_id)


def rotar(con: Connection, token: str) -> tuple[uuid.UUID, int, str]:
    """Devuelve (sesion_id, usuario_id, token nuevo)."""
    h = _hash(token)
    f = con.execute(text(
        "SELECT t.sesion_id, s.usuario_id, s.expira_en, s.revocada_en FROM tokens_refresco t "
        "JOIN sesiones s ON s.id = t.sesion_id WHERE t.hash = :h"), {"h": h}).first()
    ahora = datetime.now(timezone.utc)
    if f is None or f.revocada_en is not None or f.expira_en <= ahora:
        raise TokenInvalido
    # La condición decide quién gana si llegan dos a la vez.
    gano = con.execute(text("UPDATE tokens_refresco SET usado_en = :a WHERE hash = :h AND usado_en IS NULL"),
                       {"a": ahora, "h": h}).rowcount == 1
    if not gano:
        usado = con.execute(text("SELECT usado_en FROM tokens_refresco WHERE hash = :h"), {"h": h}).scalar_one()
        if ahora - usado <= GRACIA:
            raise RefrescoConcurrente
        revocar(con, f.sesion_id, "refresco reutilizado")
        raise TokenReutilizado
    return f.sesion_id, f.usuario_id, _emitir(con, f.sesion_id)


def revocar(con: Connection, sesion_id: uuid.UUID, motivo: str) -> None:
    con.execute(text("UPDATE sesiones SET revocada_en = now(), motivo = :m WHERE id = :i AND revocada_en IS NULL"),
                {"i": sesion_id, "m": motivo})


def revocar_todas(con: Connection, usuario_id: int, motivo: str) -> None:
    """Al cambiar la contraseña, desactivar la cuenta o a pedido del usuario."""
    con.execute(text("UPDATE sesiones SET revocada_en = now(), motivo = :m WHERE usuario_id = :u AND revocada_en IS NULL"),
                {"u": usuario_id, "m": motivo})
