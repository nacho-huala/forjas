// Base de Express 5. Express 5 envía solo los errores de handlers async al middleware de errores.
import express from "express";
import helmet from "helmet";
import { Valkey } from "iovalkey";
import { errores, limitar, mismoOrigen, pedidoId, plazo, problema } from "./borde.mjs";
import { crearLimitador } from "./limitador.mjs";

export function crearApp({ valkeyUrl, origenes = [], proxies = 0, plazoMs = 15_000, registrar = console, rutas = () => {} }) {
  const cache = new Valkey(valkeyUrl, { maxRetriesPerRequest: 1, commandTimeout: 500, enableOfflineQueue: false, lazyConnect: false });
  cache.on("error", (err) => registrar.warn({ err: err.message }, "valkey"));
  const consumir = crearLimitador(cache);
  const app = express();
  app.disable("x-powered-by");
  app.set("trust proxy", proxies); // número exacto de proxies propios; `true` deja falsificar la IP
  app.use(pedidoId, helmet({ contentSecurityPolicy: { useDefaults: false, directives: { defaultSrc: ["'none'"], frameAncestors: ["'none'"] } } }));
  app.get("/salud/viva", (_req, res) => res.json({ estado: "ok" }));
  app.get("/salud/lista", async (_req, res) => {
    try { await cache.ping(); res.json({ estado: "ok" }); } catch { problema(res, 503, "No disponible"); }
  });
  app.use(mismoOrigen(origenes), plazo(plazoMs), express.json({ limit: "1mb" }));
  rutas(app, { limitar: (regla, identidad) => limitar(consumir, regla, identidad) });
  app.use((_req, res) => problema(res, 404, "No encontrado"));
  app.use(errores(registrar));
  return { app, cerrar: () => cache.quit().catch(() => {}) };
}

export function escuchar(app, puerto, cerrar) {
  const servidor = app.listen(puerto);
  servidor.requestTimeout = 30_000;   // tiempo para RECIBIR la solicitud, no para procesarla
  servidor.headersTimeout = 10_000;
  servidor.keepAliveTimeout = 65_000; // mayor que el del balanceador, o habrá 502 intermitentes
  for (const s of ["SIGTERM", "SIGINT"]) process.once(s, () => {
    setTimeout(() => process.exit(1), 25_000).unref();
    servidor.close(async () => { await cerrar(); process.exit(0); });
    servidor.closeIdleConnections();
  });
  return servidor;
}
