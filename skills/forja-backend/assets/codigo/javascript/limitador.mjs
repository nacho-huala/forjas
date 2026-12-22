// Límite de solicitudes compartido entre procesos. Funciona con `iovalkey` o `ioredis`.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { isIP } from "node:net";

const LUA = readFileSync(new URL("./limitador.lua", import.meta.url), "utf8");

/** En IPv6 agrupa por /64: un solo cliente controla ese bloque completo. */
export function identidadIp(ip = "") {
  const limpia = ip.split("%")[0].replace(/^::ffff:(?=\d+\.)/i, "");
  if (isIP(limpia) === 4) return limpia;
  if (isIP(limpia) !== 6) return "desconocida";
  const [izq, der] = limpia.toLowerCase().split("::");
  const a = izq ? izq.split(":") : [];
  const b = der ? der.split(":") : [];
  const grupos = der === undefined ? a : [...a, ...Array(8 - a.length - b.length).fill("0"), ...b];
  return grupos.slice(0, 4).map((g) => parseInt(g, 16).toString(16)).join(":") + "::/64";
}

export function crearLimitador(cliente) {
  cliente.defineCommand("consumirFichas", { numberOfKeys: 1, lua: LUA });
  /** regla: { nombre, capacidad, porSegundo, abiertoSiFalla = true } */
  return async function consumir(regla, identidad, costo = 1) {
    const h = createHash("sha256").update(String(identidad)).digest("hex").slice(0, 32);
    try {
      const [ok, restantes, ms] = await cliente.consumirFichas(`lim:${regla.nombre}:${h}`, regla.capacidad, regla.porSegundo, costo);
      return { permitido: ok === 1, restantes, esperaS: Math.ceil(ms / 1000) };
    } catch {
      return { permitido: regla.abiertoSiFalla ?? true, restantes: 0, esperaS: 1 };
    }
  };
}
