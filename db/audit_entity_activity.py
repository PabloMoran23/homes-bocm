#!/usr/bin/env python3
"""Muestra ciega periódica: evaluar precisión requiere etiquetado humano.

Generación: python db/audit_entity_activity.py --output output/entity-review.json
Evaluación: python db/audit_entity_activity.py --labels output/entity-review.json
"""
import argparse
from datetime import date
import json
from pathlib import Path
import zlib


def evaluate(rows):
    if len(rows) < 200 or any(type(r.get("identifiable_activity")) is not bool or type(r.get("generic_form")) is not bool for r in rows):
        raise ValueError("Se requieren al menos 200 revisiones completas e independientes")
    accuracy = sum(r["identifiable_activity"] for r in rows) / len(rows)
    forms = sum(r["generic_form"] for r in rows)
    return {"reviewed": len(rows), "precision": accuracy, "generic_forms": forms,
            "passes": accuracy >= .95 and forms == 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("output/entity-review.json"))
    parser.add_argument("--labels", type=Path)
    parser.add_argument("--seed", default=date.today().isoformat())
    args = parser.parse_args()
    if args.labels:
        report = evaluate(json.loads(args.labels.read_text()))
        print(json.dumps(report))
        return 0 if report["passes"] else 1
    from ingest import connect
    from entity_reprocess import require_policy_active
    with connect() as conn:
        with conn.cursor() as cur:
            # Solo esta transacción; set_session(readonly) se filtra por el pooler.
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute("SET LOCAL statement_timeout = '60s'")
            require_policy_active(cur)
            # Muestra por páginas (TABLESAMPLE) y luego, para cada id muestreado,
            # una búsqueda por clave primaria en la vista de actividad (LATERAL
            # con OFFSET 0 para que el planificador no la convierta en un join
            # que evalúe el filtro jsonb sobre toda la tabla). Así solo se leen
            # los JSON de las filas muestreadas: como mucho 1500 ids por tabla,
            # elegidos por md5 entre todas las páginas muestreadas (no las
            # primeras en orden físico, que dejarían fuera las ingestas recientes). El ORDER BY md5 de toda la
            # vista agotaba el statement_timeout en producción.
            seed = zlib.crc32(args.seed.encode("utf-8")) % 2_000_000_000
            cur.execute("""
                WITH sp AS MATERIALIZED (
                    SELECT id FROM homes.proyecto TABLESAMPLE SYSTEM (5) REPEATABLE (%s)
                    ORDER BY md5(id::text || %s) LIMIT 1500
                ), sl AS MATERIALIZED (
                    SELECT id FROM homes.licencia TABLESAMPLE SYSTEM (5) REPEATABLE (%s)
                    ORDER BY md5(id::text || %s) LIMIT 1500
                )
                SELECT kind, id, title, url FROM (
                    SELECT 'proyecto' AS kind, x.id::text AS id, x.denominacion AS title, x.enlace AS url
                    FROM sp CROSS JOIN LATERAL (
                        SELECT a.id, a.denominacion, a.enlace FROM homes.proyecto_actividad a
                        WHERE a.id = sp.id OFFSET 0) x
                    UNION ALL
                    SELECT 'licencia', x.id::text, x.objeto, x.url
                    FROM sl CROSS JOIN LATERAL (
                        SELECT a.id, a.objeto, COALESCE(a.raw_json->>'url', a.raw_json->>'source_dataset') AS url
                        FROM homes.licencia_actividad a WHERE a.id = sl.id OFFSET 0) x
                ) sample ORDER BY md5(kind || id || %s) LIMIT 200""", (seed, args.seed, seed, args.seed, args.seed))
            rows = [{"kind": k, "id": i, "title": t, "url": u, "identifiable_activity": None, "generic_form": None} for k, i, t, u in cur.fetchall()]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
    print(f"Muestra ciega de {len(rows)} candidatos elegibles: {args.output}; requiere verificar publicación y revisión humana")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
