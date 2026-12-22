"""Límite de solicitudes compartido entre procesos. Requiere `valkey` (o `redis`, misma API)."""
import hashlib
import ipaddress
from dataclasses import dataclass
from pathlib import Path

LUA = (Path(__file__).parent / "limitador.lua").read_text(encoding="utf-8")


@dataclass(frozen=True)
class Regla:
    nombre: str
    capacidad: int       # ráfaga máxima
    por_segundo: float   # ritmo sostenido
    abierto_si_falla: bool = True  # False en login y operaciones costosas


@dataclass(frozen=True)
class Resultado:
    permitido: bool
    restantes: int
    espera_s: int


def identidad_ip(ip: str) -> str:
    """En IPv6 agrupa por /64: un solo cliente controla ese bloque completo."""
    try:
        d = ipaddress.ip_address(ip.split("%")[0])
    except ValueError:
        return "desconocida"
    if d.version == 6 and d.ipv4_mapped:
        d = d.ipv4_mapped
    return str(d) if d.version == 4 else str(ipaddress.ip_network((d, 64), strict=False))


def _clave(regla: Regla, identidad: str) -> str:
    # Se resume: puede ser un correo, y nadie debe poder inventar claves arbitrarias.
    return f"lim:{regla.nombre}:{hashlib.sha256(identidad.encode()).hexdigest()[:32]}"


def _leer(r) -> Resultado:
    return Resultado(bool(r[0]), int(r[1]), -(-int(r[2]) // 1000))


class Limitador:
    """Versión síncrona: Flask, Django, trabajadores."""

    def __init__(self, cliente):
        self._script = cliente.register_script(LUA)

    def consumir(self, regla: Regla, identidad: str, costo: int = 1) -> Resultado:
        try:
            return _leer(self._script(keys=[_clave(regla, identidad)],
                                      args=[regla.capacidad, regla.por_segundo, costo]))
        except Exception:  # la caída del almacén no debe decidir por sí sola
            return Resultado(regla.abierto_si_falla, 0, 1)


class LimitadorAsync:
    """Versión asíncrona: FastAPI."""

    def __init__(self, cliente):
        self._script = cliente.register_script(LUA)

    async def consumir(self, regla: Regla, identidad: str, costo: int = 1) -> Resultado:
        try:
            return _leer(await self._script(keys=[_clave(regla, identidad)],
                                            args=[regla.capacidad, regla.por_segundo, costo]))
        except Exception:
            return Resultado(regla.abierto_si_falla, 0, 1)
