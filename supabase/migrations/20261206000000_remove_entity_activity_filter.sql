-- Retira el filtro de publicación H01 (issue #850).
--
-- Las vistas de actividad pasan a devolver todas las filas de homes.proyecto y
-- homes.licencia. Las RPC públicas y los snapshots siguen leyendo de estas vistas,
-- así que no hace falta reescribirlas: vuelven a ver todo el dominio.
--
-- La clasificación (_entity_policy en raw) y la cola se conservan como metadato;
-- ya no ocultan nada. Las columnas se mantienen (p.* / l.*), por lo que
-- CREATE OR REPLACE es compatible y no afecta a dependientes.

CREATE OR REPLACE VIEW homes.proyecto_actividad AS
SELECT p.* FROM homes.proyecto p;

CREATE OR REPLACE VIEW homes.licencia_actividad AS
SELECT l.* FROM homes.licencia l;

-- El índice parcial solo servía al filtro retirado.
DROP INDEX IF EXISTS homes.idx_homes_proyecto_actividad_h01;

-- Tras aplicar, regenerar los snapshots públicos (fuera de esta migración, por
-- el límite de 2 min del SQL editor):
--   SELECT homes.refresh_portal_snapshots();
--   SELECT homes.refresh_map_card_snapshots();
