-- Diagnóstico de SQLite 3.37+. Solo lectura. Requiere el cliente sqlite3.
-- Probado en SQLite 3.45.
-- Uso: sqlite3 -readonly app.db < sqlite.sql
-- Con WAL activo, si -readonly falla, trabaja sobre una copia hecha con VACUUM INTO.
.headers on
.mode column
SELECT sqlite_version() AS version_del_cliente;
.print
.print == 1. Archivo (tamaño = paginas x bytes; libres = espacio recuperable con VACUUM)
SELECT (SELECT page_count FROM pragma_page_count) AS paginas, (SELECT page_size FROM pragma_page_size) AS bytes_pagina,
       (SELECT freelist_count FROM pragma_freelist_count) AS libres, (SELECT journal_mode FROM pragma_journal_mode) AS journal,
       (SELECT auto_vacuum FROM pragma_auto_vacuum) AS auto_vacuum, (SELECT user_version FROM pragma_user_version) AS user_version;
.print
.print == 2. Integridad (debe decir ok)
SELECT quick_check FROM pragma_quick_check;
.print
.print == 3. Filas que violan claves foráneas (vacío = bien)
SELECT "table" AS tabla, parent AS referencia, count(*) AS filas FROM pragma_foreign_key_check GROUP BY 1, 2;
.print
.print == 4. Tablas: estrictas, sin rowid, con clave primaria
SELECT t.name AS tabla, t.strict AS estricta, t.wr AS sin_rowid,
       EXISTS (SELECT 1 FROM pragma_table_info(t.name) c WHERE c.pk > 0) AS tiene_pk
FROM pragma_table_list t WHERE t.schema = 'main' AND t.type = 'table' AND t.name NOT LIKE 'sqlite_%' ORDER BY 1;
.print
.print == 5. Claves foráneas sin índice que empiece por su columna
SELECT m.name AS tabla, f."from" AS columna, f."table" AS referencia
FROM sqlite_schema m JOIN pragma_foreign_key_list(m.name) f
WHERE m.type = 'table' AND f.seq = 0
  AND NOT EXISTS (SELECT 1 FROM pragma_index_list(m.name) i JOIN pragma_index_info(i.name) c
                  WHERE c.seqno = 0 AND c.name = f."from" COLLATE NOCASE AND i.partial = 0)
  AND NOT EXISTS (SELECT 1 FROM pragma_table_info(m.name) p WHERE p.pk = 1 AND p.name = f."from" COLLATE NOCASE);
.print
.print == 6. Índices
SELECT m.name AS tabla, i.name AS indice, i."unique" AS unico, i.partial AS parcial,
       (SELECT group_concat(coalesce(c.name, '<expr>')) FROM pragma_index_info(i.name) c) AS columnas
FROM sqlite_schema m JOIN pragma_index_list(m.name) i WHERE m.type = 'table' ORDER BY 1, 2;
.print
.print == 7. Disparadores y vistas
SELECT type AS tipo, name AS nombre, tbl_name AS tabla FROM sqlite_schema WHERE type IN ('trigger', 'view');
