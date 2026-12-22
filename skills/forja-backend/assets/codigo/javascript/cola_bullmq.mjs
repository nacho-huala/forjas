// BullMQ 6 con Valkey o Redis. Entrega "al menos una vez": los procesadores deben ser idempotentes.
// El servidor necesita `maxmemory-policy noeviction`, o puede descartar trabajos en silencio.
// BullMQ 6 no trae cliente propio: se le entrega uno, y quien lo crea lo cierra.
import { Queue, UnrecoverableError, Worker } from "bullmq";
import { Valkey } from "iovalkey";

export function crearCola(nombre, url) {
  const con = new Valkey(url, { maxRetriesPerRequest: 1, commandTimeout: 2000 }); // desde HTTP: fallar rápido
  const cola = new Queue(nombre, {
    connection: con,
    defaultJobOptions: {
      attempts: 5, backoff: { type: "exponential", delay: 2000, jitter: 0.5 },
      removeOnComplete: { age: 86_400, count: 5000 }, removeOnFail: { age: 1_209_600 },
    },
  });
  cola.on("error", (err) => console.error({ err }, "cola"));
  return { cola, cerrar: async () => { await cola.close(); await con.quit(); } };
}

/** `procesar(datos, senal, job)` recibe una señal que se activa al vencer el plazo. */
export function crearTrabajador(nombre, url, procesar, { concurrencia = 5, plazoMs = 300_000, alFallar }) {
  const con = new Valkey(url, { maxRetriesPerRequest: null }); // lo exige el trabajador
  const trabajador = new Worker(nombre, async (job) => {
    const senal = AbortSignal.timeout(plazoMs);
    const vencido = new Promise((_, no) => senal.addEventListener("abort", () => no(senal.reason), { once: true }));
    return Promise.race([procesar(job.data, senal, job), vencido]);
  }, { connection: con, concurrency: concurrencia });
  trabajador.on("error", (err) => console.error({ err }, "trabajador"));
  trabajador.on("failed", (job, err) => {
    if (job && (err instanceof UnrecoverableError || job.attemptsMade >= job.opts.attempts)) alFallar(job, err); // fallida definitiva
  });
  // Al apagar: espera los trabajos en curso y cierra.
  return { trabajador, cerrar: async () => { await trabajador.close(); await con.quit(); } };
}

export { UnrecoverableError }; // lánzalo cuando reintentar no sirve: datos inválidos, recurso inexistente
