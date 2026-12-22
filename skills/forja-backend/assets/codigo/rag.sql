-- RAG en PostgreSQL con pgvector 0.8 o superior. Ajusta la dimensión al modelo de embeddings.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE documentos (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tenant_id    bigint NOT NULL,
  origen       text   NOT NULL,             -- URI estable en el sistema fuente
  titulo       text   NOT NULL,
  hash         bytea  NOT NULL,             -- si no cambió, no se vuelve a procesar
  grupos       bigint[] NOT NULL,           -- quién puede leerlo, copiado de la fuente
  actualizado_en timestamptz NOT NULL DEFAULT now(),
  UNIQUE (tenant_id, origen)
);

CREATE TABLE fragmentos (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  documento_id bigint NOT NULL REFERENCES documentos (id) ON DELETE CASCADE,
  tenant_id    bigint NOT NULL,
  grupos       bigint[] NOT NULL,           -- se actualiza junto con el documento
  posicion     int    NOT NULL,
  contenido    text   NOT NULL,
  modelo       text   NOT NULL,             -- no se comparan vectores de modelos distintos
  embedding    vector(1024) NOT NULL,
  busqueda     tsvector GENERATED ALWAYS AS (to_tsvector('spanish', contenido)) STORED,
  UNIQUE (documento_id, modelo, posicion)
);
CREATE INDEX fragmentos_vector ON fragmentos USING hnsw (embedding vector_cosine_ops);
CREATE INDEX fragmentos_texto  ON fragmentos USING gin (busqueda);
CREATE INDEX fragmentos_tenant ON fragmentos (tenant_id);

-- Búsqueda híbrida con permisos DENTRO de cada rama, no después, y fusión por rango recíproco (RRF).
-- $1 embedding · $2 texto · $3 tenant · $4 grupos del usuario · $5 modelo · $6 cuántos
-- Antes, en la misma transacción: SET LOCAL hnsw.iterative_scan = strict_order;
-- sin eso, el filtro se aplica después del índice y puede devolver menos resultados de los que hay.
PREPARE buscar (vector, text, bigint, bigint[], text, int) AS
WITH v AS (
  SELECT id, row_number() OVER (ORDER BY d) AS r FROM (
    SELECT id, embedding <=> $1 AS d FROM fragmentos
    WHERE tenant_id = $3 AND grupos && $4 AND modelo = $5
    ORDER BY embedding <=> $1 LIMIT 50) x
), t AS (
  SELECT id, row_number() OVER (ORDER BY p DESC) AS r FROM (
    SELECT id, ts_rank_cd(busqueda, q) AS p FROM fragmentos, websearch_to_tsquery('spanish', $2) q
    WHERE busqueda @@ q AND tenant_id = $3 AND grupos && $4 AND modelo = $5
    ORDER BY p DESC LIMIT 50) x
)
SELECT f.id, f.documento_id, f.posicion, f.contenido,
       coalesce(1.0 / (60 + v.r), 0) + coalesce(1.0 / (60 + t.r), 0) AS puntaje
FROM v FULL JOIN t USING (id) JOIN fragmentos f USING (id)
ORDER BY puntaje DESC, f.id LIMIT $6;
