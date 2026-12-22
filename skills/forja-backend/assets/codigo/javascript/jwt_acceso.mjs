// Token de acceso corto. Requiere `jose`. Clave asimétrica: quien verifica no puede emitir.
import { randomUUID } from "node:crypto";
import { SignJWT, jwtVerify } from "jose";

const ALGORITMO = "EdDSA";

export const emitir = (clavePrivada, { kid, emisor, audiencia, usuarioId, sesionId }) =>
  new SignJWT({ sid: sesionId })
    .setProtectedHeader({ alg: ALGORITMO, kid, typ: "at+jwt" })
    .setIssuer(emisor).setAudience(audiencia).setSubject(String(usuarioId))
    .setIssuedAt().setExpirationTime("10m").setJti(randomUUID())
    .sign(clavePrivada);

/** `claves`: función de jose (createLocalJWKSet o createRemoteJWKSet) o una clave pública. */
export async function verificar(token, claves, { emisor, audiencia }) {
  const { payload } = await jwtVerify(token, claves, {
    algorithms: [ALGORITMO], issuer: emisor, audience: audiencia, typ: "at+jwt", clockTolerance: 10,
    requiredClaims: ["exp", "iat", "sub", "sid"],
  });
  return payload;
}
