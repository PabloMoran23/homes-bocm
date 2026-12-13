"""Inventario de la cola de fallos (homes.municipio_dead_letter) para el agente de recuperación.

Solo lee. Un municipio sale de la cola cuando un refresh con --force termina bien
(schedule.run_due llama a release_dead_letter); este módulo nunca escribe.
"""

from __future__ import annotations

import re
import sys
from datetime import UTC, datetime
from typing import Any

from municipio.manifest import MUNICIPIOS_DIR, POC_ROOT, load_yaml

DB_DIR = POC_ROOT / "db"
if str(DB_DIR) not in sys.path:
    sys.path.insert(0, str(DB_DIR))

# Orden importa: la primera categoría que encaje gana.
_CATEGORIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("database", (
        "sync_supabase", "psycopg", "statement timeout", "canceling statement",
        "lock timeout", "deadlock", "pooler", "too many connections", "server closed the connection",
    )),
    ("empty_output", ("empty_output",)),
    ("timeout", ("schedule_timeout", "timed out", "timeout after", "read timeout", "timeout reading")),
    ("network", (
        "connection reset", "connection aborted", "connection refused", "remote end closed",
        "incompleteread", "name or service not known", "temporary failure in name resolution",
        "temporarily unavailable", "ssl", "certificate", "max retries exceeded",
    )),
    ("http_server", ("http error 5", " 500", " 502", " 503", " 504", "429", "too many requests")),
    ("http_client", ("http error 4", " 401", " 403", " 404", " 410", "forbidden", "not found")),
    ("code", (
        "traceback", "keyerror", "indexerror", "attributeerror", "typeerror", "valueerror",
        "jsondecodeerror", "unicodedecodeerror", "nonetype", "modulenotfounderror", "importerror",
    )),
)

# Qué debería intentar primero el agente para cada categoría.
SUGGESTED_ACTION = {
    "database": "retry",          # nuestro lado; la web está bien
    "timeout": "diagnose",        # puede ser lentitud puntual o paginación que creció
    "network": "retry",           # caída puntual de la web fuente
    "http_server": "retry",
    "http_client": "diagnose",    # URL movida, bloqueo o portal retirado
    "empty_output": "diagnose",   # casi siempre el HTML cambió
    "code": "fix",                # el adapter peta: PR
    "unknown": "diagnose",
}


def classify(step: str | None, error: str | None) -> str:
    text = f"{step or ''} {error or ''}".lower()
    for name, markers in _CATEGORIES:
        if any(m in text for m in markers):
            return name
    return "unknown"


def _manifest_info(slug: str) -> dict[str, Any]:
    path = MUNICIPIOS_DIR / slug / "manifest.yaml"
    if not path.is_file():
        return {"exists": False}
    raw = load_yaml(path) or {}
    portal = raw.get("portal") or {}
    sched = raw.get("schedule") or {}
    adapter = str(portal.get("adapter") or "")
    module = adapter.partition(":")[0]
    adapter_path = POC_ROOT / (module.replace(".", "/") + ".py") if module else None
    enabled = sched.get("enabled")
    return {
        "exists": True,
        "path": str(path.relative_to(POC_ROOT)),
        "nombre": raw.get("nombre"),
        "base_url": portal.get("base_url"),
        "adapter": adapter or None,
        "adapter_path": str(adapter_path.relative_to(POC_ROOT)) if adapter_path and adapter_path.is_file() else None,
        "schedule_enabled": True if enabled is None else str(enabled).strip().lower() in ("1", "true", "yes", "sí", "si"),
    }


def _urls(error: str | None) -> list[str]:
    found = (u.rstrip(".:;") for u in re.findall(r"https?://[^\s'\"<>),]+", error or ""))
    return sorted(set(found))[:5]


def build_entries(
    rows: list[tuple[str, str | None, str | None, datetime | None]],
    last_ingest: dict[str, datetime],
    *,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    now = now or datetime.now(UTC)
    out: list[dict[str, Any]] = []
    for slug, step, error, parked_at in rows:
        if parked_at is not None and parked_at.tzinfo is None:
            parked_at = parked_at.replace(tzinfo=UTC)
        last = last_ingest.get(slug)
        category = classify(step, error)
        out.append({
            "slug": slug,
            "failed_step": step,
            "category": category,
            "suggested_action": SUGGESTED_ACTION[category],
            "error": (error or "")[:1500],
            "error_urls": _urls(error),
            "parked_at": parked_at.isoformat() if parked_at else None,
            "parked_days": round((now - parked_at).total_seconds() / 86400, 1) if parked_at else None,
            "last_ingest_at": last.isoformat() if last else None,
            "manifest": _manifest_info(slug),
        })
    # Lo más antiguo primero: más tiempo sin datos frescos.
    out.sort(key=lambda e: e["parked_at"] or "")
    return out


def fetch_rows(conn=None) -> list[tuple[str, str | None, str | None, datetime | None]]:
    from ingest import SCHEMA, _owned_conn

    with _owned_conn(conn) as c, c.cursor() as cur:
        cur.execute(
            f"SELECT slug, failed_step, error, created_at FROM {SCHEMA}.municipio_dead_letter ORDER BY created_at"
        )
        return [tuple(r) for r in cur.fetchall()]


def list_payload(conn=None) -> dict[str, Any]:
    from ingest import available, fetch_last_ingest_at

    if not available() and conn is None:
        raise RuntimeError("Falta SUPABASE_DB_URL o DATABASE_URL para leer la cola de fallos")
    rows = fetch_rows(conn)
    entries = build_entries(rows, fetch_last_ingest_at(conn=conn))
    by_cat: dict[str, int] = {}
    for e in entries:
        by_cat[e["category"]] = by_cat.get(e["category"], 0) + 1
    return {"total": len(entries), "by_category": by_cat, "entries": entries}
