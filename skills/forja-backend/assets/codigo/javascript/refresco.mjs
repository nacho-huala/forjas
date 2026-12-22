// Tokens de refresco opacos, de un solo uso, con detección de reutilización. Usa `pg` y `esquema.sql`.
// `con` es un cliente dentro de una transacción. Confirma SIEMPRE, también ante TokenReutilizado:
// si se revierte, la revocación se pierde. `enTransaccion` ya lo hace.
import { createHash, randomBytes, randomUUID } from "node:crypto";

const GRACIA_MS = 10_000; // dos pestañas que refrescan a la vez no son un robo

export class TokenInvalido extends Error {}          // 401: iniciar sesión
export class RefrescoConcurrente extends Error {}    // 409: reintentar con la cookie nueva
export class TokenReutilizado extends TokenInvalido {} // sesión revocada: registrar y avisar

const hash = (t) => createHash("sha256").update(t).digest();

async function emitir(con, sesionId) {
  const token = randomBytes(32).toString("base64url");
  await con.query("INSERT INTO tokens_refresco (hash, sesion_id) VALUES ($1, $2)", [hash(token), sesionId]);
  return token;
}

export async function abrir(con, usuarioId, dias = 30) {
  const sesionId = randomUUID();
  await con.query("INSERT INTO sesiones (id, usuario_id, expira_en) VALUES ($1, $2, now() + make_interval(days => $3))", [sesionId, usuarioId, dias]);
  return { sesionId, token: await emitir(con, sesionId) };
}

export async function rotar(con, token) {
  const h = hash(token);
  const { rows: [f] } = await con.query(
    `SELECT t.sesion_id, s.usuario_id, s.revocada_en IS NULL AND s.expira_en > now() AS vigente
     FROM tokens_refresco t JOIN sesiones s ON s.id = t.sesion_id WHERE t.hash = $1`, [h]);
  if (!f?.vigente) throw new TokenInvalido();
  // La condición decide quién gana si llegan dos a la vez.
  const { rowCount } = await con.query("UPDATE tokens_refresco SET usado_en = clock_timestamp() WHERE hash = $1 AND usado_en IS NULL", [h]);
  if (rowCount !== 1) {
    const { rows: [u] } = await con.query("SELECT extract(epoch FROM clock_timestamp() - usado_en) * 1000 AS ms FROM tokens_refresco WHERE hash = $1", [h]);
    if (Number(u.ms) <= GRACIA_MS) throw new RefrescoConcurrente();
    await revocar(con, f.sesion_id, "refresco reutilizado");
    throw new TokenReutilizado();
  }
  return { sesionId: f.sesion_id, usuarioId: f.usuario_id, token: await emitir(con, f.sesion_id) };
}

export const revocar = (con, sesionId, motivo) =>
  con.query("UPDATE sesiones SET revocada_en = now(), motivo = $2 WHERE id = $1 AND revocada_en IS NULL", [sesionId, motivo]);

/** Al cambiar la contraseña, desactivar la cuenta o a pedido del usuario. */
export const revocarTodas = (con, usuarioId, motivo) =>
  con.query("UPDATE sesiones SET revocada_en = now(), motivo = $2 WHERE usuario_id = $1 AND revocada_en IS NULL", [usuarioId, motivo]);

export async function enTransaccion(pool, f) {
  const con = await pool.connect();
  try {
    await con.query("BEGIN");
    try {
      const r = await f(con);
      await con.query("COMMIT");
      return r;
    } catch (e) {
      await con.query(e instanceof TokenReutilizado ? "COMMIT" : "ROLLBACK");
      throw e;
    }
  } finally {
    con.release();
  }
}
