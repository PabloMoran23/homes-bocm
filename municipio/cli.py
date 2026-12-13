from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from municipio.manifest import list_manifest_slugs, load_manifest
from municipio.orchestrator import run, run_many


def _add_municipio_arg(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--municipio",
        "-m",
        action="append",
        dest="municipios",
        help="Slug del municipio (repetible). Omite para --all-pilot.",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Orquestador multi-municipio: licencias y proyectos desde portal del ayuntamiento."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    orch = sub.add_parser("run", help="Ejecutar pasos del pipeline")
    _add_municipio_arg(orch)
    orch.add_argument(
        "--step",
        choices=[
            "all",
            "backfill",
            "update",
            "proyectos_backfill",
            "proyectos_update",
            "licencias_backfill",
            "licencias_update",
            "anuncios_update",
            "enrich_geometry",
            "geocode",
            "sync_supabase",
            "validate",
        ],
        default="all",
    )
    orch.add_argument(
        "--pilot",
        action="store_true",
        help="Ejecutar los 3 municipios piloto (mostoles, getafe, pozuelo-de-alarcon)",
    )

    sub.add_parser("list", help="Listar slugs con manifest")

    match_p = sub.add_parser("match", help="Cruzar proyectos del ayuntamiento con BOCM")
    _add_municipio_arg(match_p)
    match_p.add_argument("--pilot", action="store_true")
    match_p.add_argument(
        "--min-score",
        type=float,
        default=0.35,
        help="Umbral mínimo de similitud (0-1, default 0.35)",
    )
    match_p.add_argument(
        "--no-mutual",
        action="store_true",
        help="No exigir que el match sea el mejor en ambas direcciones",
    )

    val = sub.add_parser("validate", help="Solo generar parity-report")
    _add_municipio_arg(val)
    val.add_argument("--pilot", action="store_true")

    q = sub.add_parser("queue", help="Cola de onboarding automático de municipios")
    qsub = q.add_subparsers(dest="queue_command", required=True)
    qinit = qsub.add_parser(
        "init",
        help="Inicializar cola desde CSVs BOCM + CCAA (history_parsed_incremental)",
    )
    qinit.add_argument(
        "--min-count",
        type=int,
        default=1,
        help="Mínimo de apariciones parseadas por municipio (default: 1 = lista completa)",
    )
    qinit.add_argument(
        "--from-summary",
        action="store_true",
        help="Legacy: usar web/public/data/summary.json (top 50, truncado)",
    )
    qsub.add_parser("status", help="Estado de la cola")
    qsub.add_parser("next", help="Ver siguiente municipio pendiente (sin reservar)")
    qsub.add_parser("claim", help="Reservar siguiente municipio (in_progress)")
    qdone = qsub.add_parser("done", help="Marcar municipio como completado")
    qdone.add_argument("--municipio", "-m", required=True)
    qdone.add_argument("--pr-url", default=None)
    qdone.add_argument("--notes", default=None)
    qfail = qsub.add_parser("fail", help="Marcar municipio como fallido")
    qfail.add_argument("--municipio", "-m", required=True)
    qfail.add_argument("--error", required=True)

    sched = sub.add_parser("schedule", help="Cadencia de refresh de scrapers municipales")
    ssub = sched.add_subparsers(dest="schedule_command", required=True)
    due_p = ssub.add_parser("due", help="Listar municipios que toca refrescar")
    run_p = ssub.add_parser("run", help="Refrescar un lote (los más viejos / nunca ingestados)")
    for sp in (due_p, run_p):
        sp.add_argument(
            "--interval-days",
            type=int,
            default=15,
            help="Días sin ingest para considerarlo due (default 15)",
        )
        sp.add_argument(
            "--limit",
            type=int,
            default=20,
            help="Máximo de municipios por corrida (default 20)",
        )
        sp.add_argument("--include-madrid", action="store_true", help="Incluir Madrid capital")
        sp.add_argument(
            "--municipio",
            "-m",
            action="append",
            dest="municipios",
            help="Restringir a estos slugs (repetible)",
        )
        sp.add_argument("--shard", type=int, default=0,
                        help="Partición a procesar (0..shards-1), para trabajos en paralelo")
        sp.add_argument("--shards", type=int, default=1,
                        help="Número de particiones (default 1: sin reparto)")
    run_p.add_argument("--step", default="update", help="Paso del orquestador (default: update)")
    run_p.add_argument("--timeout-minutes", type=float, default=30,
                       help="Tiempo máximo por municipio antes de enviarlo a DLQ (default: 30)")
    run_p.add_argument("--budget-minutes", type=float, default=None,
                       help="Tiempo total de la corrida: no empieza un municipio que no quepa")
    run_p.add_argument("--max-fail-ratio", type=float, default=1.0,
                       help="Proporción de municipios fallidos tolerada en la corrida programada "
                            "(default 1.0: cualquier fallo da error). Los errores de base de datos "
                            "y, con --municipio o --force, cualquier fallo o aplazamiento dan error siempre")
    run_p.add_argument("--dry-run", action="store_true", help="Solo mostrar el lote, no scrapear")
    run_p.add_argument(
        "--force",
        action="store_true",
        help="Ignorar last_ingest_at (útil con --municipio)",
    )

    audit = sub.add_parser("audit-geometry", help="Auditar fuentes GIS de municipios en cola")
    audit.add_argument(
        "--all-done",
        action="store_true",
        help="Auditar todos los municipios con status=done en queue.yaml",
    )
    _add_municipio_arg(audit)

    sub.add_parser("export-admin", help="JSON para panel admin web (municipios / bots)")

    sub.add_parser("merge-review", help="JSON de PRs abiertas de onboarding (merge babysitter)")

    dlq = sub.add_parser("dlq", help="Cola de fallos del refresh (solo lectura)")
    dlq_sub = dlq.add_subparsers(dest="dlq_command", required=True)
    dlq_list = dlq_sub.add_parser("list", help="JSON con los municipios aparcados, clasificados")
    dlq_list.add_argument("--municipio", "-m", action="append", dest="municipios",
                          help="Filtrar por slug (repetible)")

    args = parser.parse_args(argv)

    if args.command == "list":
        for slug in list_manifest_slugs():
            print(slug)
        return 0

    if args.command == "schedule":
        from municipio import schedule as smod

        slugs = args.municipios or None
        if args.schedule_command == "due":
            plan = smod.due_plan(
                interval_days=args.interval_days,
                limit=args.limit,
                include_madrid=args.include_madrid,
                slugs=slugs,
                shard=args.shard,
                shards=args.shards,
            )
            print(json.dumps(plan, indent=2, ensure_ascii=False, default=str))
            return 0
        if args.schedule_command == "run":
            payload = smod.run_due(
                interval_days=args.interval_days,
                limit=args.limit,
                step=args.step,
                include_madrid=args.include_madrid,
                slugs=slugs,
                dry_run=args.dry_run,
                force=args.force,
                timeout_seconds=args.timeout_minutes * 60,
                shard=args.shard,
                shards=args.shards,
                budget_seconds=args.budget_minutes * 60 if args.budget_minutes else None,
            )
            print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))
            summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
            if summary_path and not args.dry_run:
                with open(summary_path, "a", encoding="utf-8") as fh:
                    fh.write(smod.step_summary_markdown(payload))
            if args.dry_run:
                # Sin estado de la cola el plan no es fiable.
                return 1 if payload.get("db_errors") else 0
            # Con municipios pedidos a mano o --force, cualquier fallo o
            # aplazamiento es rojo: alguien espera ver ese municipio hecho.
            strict = bool(slugs) or args.force
            return 1 if smod.run_should_fail(payload, args.max_fail_ratio, strict=strict) else 0

    if args.command == "audit-geometry":
        from municipio.geometry_audit import audit_slugs, load_queue_done_slugs, write_audit

        slugs = args.municipios or []
        if getattr(args, "all_done", False):
            slugs = load_queue_done_slugs()
        if not slugs:
            print("Indica --municipio <slug> o --all-done", file=sys.stderr)
            return 2
        path = write_audit(slugs)
        print(json.dumps(audit_slugs(slugs), indent=2, ensure_ascii=False))
        print(f"\nAudit escrito en: {path}", file=sys.stderr)
        return 0

    if args.command == "queue":
        from municipio import queue as qmod

        if args.queue_command == "init":
            if getattr(args, "from_summary", False):
                qmod.init_from_summary(min_bocm_count=args.min_count)
            else:
                qmod.init_from_bocm_data(min_bocm_count=args.min_count)
            print(json.dumps(qmod.queue_status(), indent=2, ensure_ascii=False))
            return 0
        if args.queue_command == "status":
            print(json.dumps(qmod.queue_status(), indent=2, ensure_ascii=False))
            return 0
        if args.queue_command == "next":
            nxt = qmod.pick_next()
            print(json.dumps(nxt, indent=2, ensure_ascii=False))
            return 0
        if args.queue_command == "claim":
            claimed = qmod.claim_next()
            print(json.dumps(claimed, indent=2, ensure_ascii=False))
            return 0 if claimed else 1
        if args.queue_command == "done":
            entry = qmod.mark_status(
                args.municipio,
                "done",
                pr_url=args.pr_url,
                notes=args.notes,
            )
            print(json.dumps(entry, indent=2, ensure_ascii=False))
            return 0
        if args.queue_command == "fail":
            entry = qmod.mark_status(
                args.municipio,
                "failed",
                error=args.error,
            )
            print(json.dumps(entry, indent=2, ensure_ascii=False))
            return 0

    if args.command == "export-admin":
        from municipio.export_admin import build_municipio_admin_payload

        print(json.dumps(build_municipio_admin_payload(), ensure_ascii=False, indent=2))
        return 0

    if args.command == "dlq":
        from municipio import dlq as dmod

        try:
            payload = dmod.list_payload()
        except Exception as exc:  # sin inventario fiable el agente debe parar
            print(f"dlq list: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 2
        if args.municipios:
            wanted = set(args.municipios)
            payload = dmod.summarize([e for e in payload["entries"] if e["slug"] in wanted])
        print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))
        return 0

    if args.command == "merge-review":
        from municipio.merge_babysitter import build_merge_review_payload

        print(json.dumps(build_merge_review_payload(), ensure_ascii=False, indent=2))
        return 0

    pilot_slugs = ["mostoles", "getafe", "pozuelo-de-alarcon"]
    slugs = args.municipios or []
    if getattr(args, "pilot", False):
        slugs = pilot_slugs
    if not slugs:
        print("Indica --municipio <slug> o --pilot", file=sys.stderr)
        return 2

    if args.command == "match":
        from municipio.match_bocm import match_many, match_proyectos, write_match_outputs

        if len(slugs) == 1:
            m = load_manifest(slugs[0])
            result = match_proyectos(
                m,
                min_score=args.min_score,
                mutual_best=not args.no_mutual,
            )
            paths = write_match_outputs(m, result)
            out = {k: v for k, v in result.items() if k != "matches"}
            out["paths"] = paths
            print(json.dumps(out, indent=2, ensure_ascii=False))
        else:
            payload = match_many(
                slugs,
                min_score=args.min_score,
                mutual_best=not args.no_mutual,
            )
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    if args.command == "validate":
        if len(slugs) == 1:
            m = load_manifest(slugs[0])
            from municipio import validate as v

            path = v.write_parity_report(m)
            print(json.dumps(json.loads(path.read_text(encoding="utf-8")), indent=2, ensure_ascii=False))
        else:
            from municipio import validate as v

            path = v.write_global_parity_report(slugs, load_manifest)
            print(path.read_text(encoding="utf-8"))
        return 0

    if args.command == "run":
        if len(slugs) == 1:
            result = run(load_manifest(slugs[0]), args.step)
        else:
            result = run_many(slugs, args.step)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        runs = result.get("municipios", {}).values() if "municipios" in result else [result]
        return int(any(
            "error" in step_result
            for item in runs
            for step_result in item.get("steps", {}).values()
        ))

    return 0
