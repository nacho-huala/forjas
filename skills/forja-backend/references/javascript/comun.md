# JavaScript y TypeScript: común

**Versiones (2026-12-22):** Node 24 o 26, ambas LTS; la 22 sigue en mantenimiento; 20 y 25 terminaron. TypeScript en modo `strict`, también con `noUncheckedIndexedAccess`. ESM en proyectos nuevos.

| Para | Usar | Evitar |
|---|---|---|
| Validar | Zod 4, Valibot, ArkType (cualquiera con Standard Schema) | Tipos sin validación: desaparecen al compilar |
| Contraseñas | `argon2` | SHA, `bcrypt` con más de 72 bytes |
| JWT | `jose` | `jwt.decode()`: **no verifica** |
| OIDC | `openid-client` 6, Better Auth | `arctic`, sin soporte |
| CSRF | Comprobación de origen (`borde.mjs`), `csrf-csrf` | `csurf`, archivado |
| Valkey o Redis | `iovalkey`, `@valkey/valkey-glide`, `ioredis` | — |
| Colas | BullMQ, pg-boss | Promesas sin esperar |
| HTTP saliente | `fetch` con `AbortSignal.timeout()`; `undici` | `request`, `fetch` sin señal |
| Corte de circuito | `opossum`, `cockatiel` | — |
| Registro | `pino` con `redact` | `console.log` |
| Pruebas | Vitest o `node:test`, Testcontainers | Simular la base |

## ORM y migraciones
| | A favor | Cuidado |
|---|---|---|
| **Drizzle** | Cercano a SQL, liviano | Aún 0.x: fija la versión |
| **Prisma** | Esquema claro, buena experiencia | Ver abajo |
| **TypeORM** 1.x | Integración con NestJS | Relaciones y tipos menos estrictos; `synchronize: false` |
| **Kysely** | SQL tipado, sin magia | Migraciones con `kysely-ctl` |

**Trampa de Prisma:** `npm install prisma` instala hoy la **8, versión candidata**: no lee `schema.prisma` ni tiene `generate`, `migrate dev` o `db push`. Para un proyecto existente o si buscas estabilidad, fija `prisma@^7` y `@prisma/client@^7`, y usa `npx prisma@7`. Confirma el estado en prisma.io/docs/orm/release-status.

SQL propio con parámetros: `sql\`…\`` de Drizzle o Kysely, `$queryRaw` con plantilla en Prisma. **Nunca** `$queryRawUnsafe` ni `sql.raw` con datos externos.

Con `pg`: `max: 10`, `connectionTimeoutMillis: 2000`, `statement_timeout: 5000`, `idle_in_transaction_session_timeout: 10000`. En una transacción, **el mismo cliente** para todas las sentencias: `pool.query("BEGIN")` toma conexiones distintas.

## El event loop
Un proceso, un hilo para tu código. Cálculo, `JSON.parse` de varios MB, expresiones regulares costosas o criptografía síncrona detienen a todos. Usa `worker_threads` o una cola. Mide el retraso con `perf_hooks.monitorEventLoopDelay`.

- Toda promesa se espera o se maneja. Regla `no-floating-promises` activa. Un rechazo sin manejar termina el proceso, y está bien que así sea: registra y reinicia, no lo ocultes.
- `Promise.all` sobre mil elementos lanza mil a la vez: limita con `p-limit`.
- `Promise.race` con un plazo **no cancela** lo que perdió. Pasa un `AbortSignal`.
- `AsyncLocalStorage` para el contexto de la solicitud.
- Prototipos: no mezcles objetos del usuario con fusiones recursivas; `Map` u `Object.create(null)` para diccionarios.

## Dependencias
El registro de npm sufre campañas de paquetes maliciosos. `npm ci`, archivo de bloqueo revisado, scripts de instalación desactivados salvo excepción, demora de unos días para versiones nuevas (`minimumReleaseAge` en pnpm) y la menor cantidad posible. Publicar, con procedencia y sin tokens de larga vida.

## Proceso
`node dist/main.js`, no `npm start`, para recibir señales. `NODE_ENV=production`. Memoria con `--max-old-space-size` acorde al contenedor. Un proceso por contenedor.
