-- PostgreSQL. Intégralo como migración del proyecto y adapta tipos a otro motor.

-- Una sesión por inicio en un dispositivo. Revocarla cierra también su cadena de refresco.
CREATE TABLE sesiones (
  id            uuid PRIMARY KEY,
  usuario_id    bigint NOT NULL,                    -- REFERENCES usuarios (id) ON DELETE CASCADE
  creada_en     timestamptz NOT NULL DEFAULT now(),
  expira_en     timestamptz NOT NULL,               -- límite absoluto: rotar no lo extiende
  revocada_en   timestamptz,
  motivo        text
);
CREATE INDEX sesiones_usuario ON sesiones (usuario_id) WHERE revocada_en IS NULL;

CREATE TABLE tokens_refresco (
  hash       bytea PRIMARY KEY,                     -- SHA-256 del token; el token nunca se guarda
  sesion_id  uuid NOT NULL REFERENCES sesiones (id) ON DELETE CASCADE,
  creado_en  timestamptz NOT NULL DEFAULT now(),
  usado_en   timestamptz
);
CREATE INDEX tokens_refresco_sesion ON tokens_refresco (sesion_id);

-- Respuestas guardadas por Idempotency-Key.
CREATE TABLE idempotencia (
  usuario_id  bigint NOT NULL,
  clave       text   NOT NULL CHECK (length(clave) BETWEEN 8 AND 200),
  huella      bytea  NOT NULL,                      -- hash de método, ruta y cuerpo
  estado      int,                                  -- NULL mientras se procesa
  respuesta   jsonb,
  creada_en   timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (usuario_id, clave)
);

-- Outbox: el evento se escribe en la misma transacción que el cambio de negocio.
CREATE TABLE eventos_salida (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  evento_id    uuid NOT NULL UNIQUE,                -- los consumidores deduplican con este valor
  tipo         text NOT NULL,
  datos        jsonb NOT NULL,
  creado_en    timestamptz NOT NULL DEFAULT now(),
  publicado_en timestamptz,
  intentos     int NOT NULL DEFAULT 0
);
CREATE INDEX eventos_pendientes ON eventos_salida (id) WHERE publicado_en IS NULL;

-- Inbox: cada consumidor registra lo que ya procesó, en la misma transacción que su efecto.
CREATE TABLE eventos_procesados (
  consumidor   text NOT NULL,
  evento_id    uuid NOT NULL,
  procesado_en timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (consumidor, evento_id)
);
