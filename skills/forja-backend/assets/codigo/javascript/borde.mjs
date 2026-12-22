// Middlewares de Express 5, válidos también en NestJS con la plataforma Express (app.use).
import { randomUUID } from "node:crypto";
import { identidadIp } from "./limitador.mjs";

const SEGUROS = new Set(["GET", "HEAD", "OPTIONS"]);

export function problema(res, estado, titulo, extra = {}, cabeceras = {}) {
  if (res.headersSent) return res.end();
  return res.status(estado).set(cabeceras).type("application/problem+json")
    .send(JSON.stringify({ type: "about:blank", title: titulo, status: estado, request_id: res.locals.pedidoId, ...extra }));
}

export function pedidoId(req, res, next) {
  const previo = req.get("x-request-id") ?? "";
  res.locals.pedidoId = /^[\w-]{8,64}$/.test(previo) ? previo : randomUUID();
  res.set({ "X-Request-ID": res.locals.pedidoId, "Cache-Control": "no-store" });
  next();
}

/** CSRF: el navegador declara de dónde viene. Sin cabeceras, no es un navegador moderno. */
export const mismoOrigen = (origenes = []) => (req, res, next) => {
  if (SEGUROS.has(req.method)) return next();
  const sitio = req.get("sec-fetch-site");
  const origen = req.get("origin");
  const propio = origen !== undefined && origen.split("://")[1] === req.get("host");
  if (origenes.includes(origen) || sitio === "same-origin" || sitio === "none" || (!sitio && (!origen || propio))) return next();
  problema(res, 403, "Origen no permitido");
};

/** Responde 503 al vencer y avisa por `req.senal`. Node no detiene código en curso: pasa la señal a fetch, SDK y consultas. */
export const plazo = (ms) => (req, res, next) => {
  const control = new AbortController();
  req.senal = control.signal;
  const reloj = setTimeout(() => {
    control.abort(new DOMException("plazo agotado", "TimeoutError"));
    problema(res, 503, "La operación tardó demasiado", {}, { "Retry-After": "5" });
  }, ms);
  res.once("close", () => {
    clearTimeout(reloj);
    if (!res.writableFinished) control.abort(); // el cliente se fue
  });
  next();
};

export const limitar = (consumir, regla, identidad = (req) => identidadIp(req.ip)) => async (req, res, next) => {
  const r = await consumir(regla, identidad(req));
  if (r.permitido) return next();
  problema(res, 429, "Demasiadas solicitudes", {}, { "Retry-After": String(Math.max(1, r.esperaS)) });
};

/** Último middleware. Los errores 4xx de las librerías traen `status`; lo demás no se muestra. */
export const errores = (registrar) => (err, req, res, _next) => {
  if (res.headersSent) return res.destroy(); // ya respondió el plazo, o se cortó a mitad del envío
  const estado = Number.isInteger(err.status) && err.status >= 400 && err.status < 500 ? err.status : 500;
  if (estado === 500) registrar.error({ err, pedidoId: res.locals.pedidoId }, "error no controlado");
  const titulos = { 400: "Solicitud no válida", 413: "Cuerpo demasiado grande", 415: "Formato no admitido" };
  problema(res, estado, estado === 500 ? "Error interno" : err.publico ?? titulos[estado] ?? "Solicitud rechazada", err.detalles ? { errors: err.detalles } : {});
};
