"""Outbox e inbox sobre `esquema.sql`. Independiente del transporte (RabbitMQ, Valkey Streams, Kafka, NATS)."""
import json
import uuid
from collections.abc import Callable

from sqlalchemy import Connection, Engine, text


def emitir(con: Connection, tipo: str, datos: dict) -> uuid.UUID:
    """En la MISMA transacción que el cambio de negocio: se guardan ambos o ninguno."""
    evento_id = uuid.uuid4()
    con.execute(text("INSERT INTO eventos_salida (evento_id, tipo, datos) VALUES (:i, :t, cast(:d AS jsonb))"),
                {"i": evento_id, "t": tipo, "d": json.dumps(datos)})
    return evento_id


def publicar_pendientes(motor: Engine, publicar: Callable[[uuid.UUID, str, dict], None], lote: int = 100) -> int:
    """Un proceso lo llama en bucle. `publicar` vuelve solo cuando el broker confirmó; si falla, lanza.

    Puede repetir un evento si el proceso cae antes de confirmar: por eso existe `una_vez`.
    Con varios publicadores el orden no está garantizado.
    """
    with motor.begin() as con:
        filas = con.execute(text(
            "SELECT id, evento_id, tipo, datos FROM eventos_salida WHERE publicado_en IS NULL "
            "ORDER BY id LIMIT :n FOR UPDATE SKIP LOCKED"), {"n": lote}).all()
        listos = 0
        for f in filas:
            try:
                publicar(f.evento_id, f.tipo, f.datos)
            except Exception:
                con.execute(text("UPDATE eventos_salida SET intentos = intentos + 1 WHERE id = :i"), {"i": f.id})
                break  # broker caído: conserva el orden y reintenta en la próxima vuelta
            con.execute(text("UPDATE eventos_salida SET publicado_en = now() WHERE id = :i"), {"i": f.id})
            listos += 1
        return listos


def una_vez(con: Connection, consumidor: str, evento_id: uuid.UUID) -> bool:
    """True si toca procesarlo. En la misma transacción que el efecto; confirma el mensaje al broker después."""
    return con.execute(text(
        "INSERT INTO eventos_procesados (consumidor, evento_id) VALUES (:c, :e) ON CONFLICT DO NOTHING"),
        {"c": consumidor, "e": evento_id}).rowcount == 1
