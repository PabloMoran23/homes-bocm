"""Inventario de la cola de fallos (homes.municipio_dead_letter) para el agente de recuperación.

Solo lee. Un municipio sale de la cola cuando un refresh con --force termina bien
(schedule.run_due llama a release_dead_letter); este módulo nunca escribe.

Conexión: DLQ_READONLY_DB_URL (rol con SELECT sobre municipio_dead_letter y
municipio). Solo este módulo lee esa variable, así que ningún otro código del repo
puede escribir con ella. Sin ella cae a SUPABASE_DB_URL/DATABASE_URL (uso local).
"""

from __future__ import annotations

import os
import re
import sys
from datetime import UTC, datetime
from typing import Any

from municipio.manifest import MUNICIPIOS_DIR, POC_ROOT, load_yaml

DB_DIR = POC_ROOT / "db"
if str(DB_DIR) not in sys.path:
    sys.path.insert(0, str(DB_DIR))

READONLY_ENV = "DLQ_READONLY_DB_URL"
SCHEMA = "homes"

# Fallo de conexión o de carga de la base: reintentar. El resto de errores del
# paso de sync son datos mal formados del adapter (NOT NULL, fecha inválida…).
_DB_TRANSIENT = (
    "statement timeout", "canceling statement", "lock timeout", "deadlock", "pooler",
    "too many connections", "server closed the connection", "connection", "could not connect",
    "timeout", "read-only transaction", "ssl syscall", "eof detected", "could not serialize",
    "terminating connection", "recovery",
)
_HTTP_SERVER = re.compile(
    r"http error (5\d\d|429)|\b(5\d\d|429) (server error|too many)|too many requests|service unavailable"
    r"|bad gateway|gateway time-?out"
)
_HTTP_CLIENT = re.compile(r"http error 4\d\d|\b4\d\d client error|\bforbidden\b|\bnot found\b")

# Orden importa: la primera categoría que encaje gana.
_CATEGORIES: tuple[tuple[str, Any], ...] = (
    ("empty_output", ("empty_output",)),
    ("timeout", ("schedule_timeout", "municipio_timeout")),
    ("http_server", _HTTP_SERVER),
    ("http_client", _HTTP_CLIENT),
    ("network", (
        "timed out", "timeout", "connection reset", "connection aborted", "connection refused",
        "remote end closed", "incompleteread", "name or service not known",
        "temporary failure in name resolution", "temporarily unavailable", "sslerror",
        "ssl:", "certificate verify failed", "max retries exceeded",
    )),
    ("code", (
        "traceback", "keyerror", "indexerror", "attributeerror", "typeerror", "valueerror",
        "jsondecodeerror", "unicodedecodeerror", "nonetype", "modulenotfounderror", "importerror",
        "list index out of range", "has no attribute", "not subscriptable", "unsupported operand",
        "not iterable", "invalid literal", "does not match format", "expecting value",
    )),
)

# Qué debería intentar primero el agente para cada categoría.
SUGGESTED_ACTION = {
    "database": "retry",          # nuestro lado; la web está bien
    "data": "diagnose",           # el adapter emite datos que la base rechaza
    "timeout": "diagnose",        # paginación que creció o adapter lento
    "network": "retry",           # caída puntual de la web fuente
    "http_server": "retry",
    "http_client": "diagnose",    # URL movida, bloqueo o portal retirado
    "empty_output": "diagnose",   # casi siempre el HTML cambió
    "code": "fix",                # el adapter peta: PR
    "unknown": "diagnose",
}


def _matches(rule: Any, text: str) -> bool:
    if isinstance(rule, re.Pattern):
        return bool(rule.search(text))
    return any(m in text for m in rule)


def classify(step: str | None, error: str | None) -> str:
    step_l = (step or "").lower()
    err_l = (error or "").lower()
    # Timeout del municipio mientras escribía en la base: es de nuestro lado.
    if "(sync_supabase)" in err_l:
        return "database"
    if step_l == "sync_supabase":
        return "database" if any(m in err_l for m in _DB_TRANSIENT) else "data"
    text = f"{step_l} {err_l}"
    for name, rule in _CATEGORIES:
        if _matches(rule, text):
            return name
    return "unknown"


def _test_belongs(test_stem: str, stem: str) -> bool:
    """test_<slug> o test_<slug>_<algo>, salvo que <slug>_<algo> sea otro municipio
    (test_alameda_de_la_sagra no es de alameda)."""
    if test_stem == f"test_{stem}":
        return True
    if not test_stem.startswith(f"test_{stem}_"):
        return False
    rest = test_stem[len("test_"):]
    parts = rest.split("_")
    # Prefijos más largos que el slug que sean otro municipio con manifest.
    for i in range(len(stem.split("_")) + 1, len(parts) + 1):
        if (MUNICIPIOS_DIR / "-".join(parts[:i])).is_dir():
            return False
    return True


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
    stem = slug.replace("-", "_")
    tests = sorted(t for t in (POC_ROOT / "municipio").glob(f"test_{stem}*.py") if _test_belongs(t.stem, stem))
    enabled = sched.get("enabled")
    return {
        "exists": True,
        "path": str(path.relative_to(POC_ROOT)),
        "nombre": raw.get("nombre"),
        "base_url": portal.get("base_url"),
        "adapter": adapter or None,
        "adapter_path": str(adapter_path.relative_to(POC_ROOT)) if adapter_path and adapter_path.is_file() else None,
        "test_candidates": [str(t.relative_to(POC_ROOT)) for t in tests],
        "schedule_enabled": True if enabled is None else str(enabled).strip().lower() in ("1", "true", "yes", "sí", "si"),
    }


def _urls(error: str | None) -> list[str]:
    found = (u.rstrip(".:;") for u in re.findall(r"https?://[^\s'\"<>),]+", error or ""))
    return sorted(set(found))[:5]


def _utc(ts: datetime | None) -> datetime | None:
    if ts is not None and ts.tzinfo is None:
        return ts.replace(tzinfo=UTC)
    return ts


def build_entries(
    rows: list[tuple[str, str | None, str | None, datetime | None]],
    last_ingest: dict[str, datetime],
    *,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    now = now or datetime.now(UTC)
    out: list[dict[str, Any]] = []
    for slug, step, error, failed_at in rows:
        failed_at = _utc(failed_at)
        last = _utc(last_ingest.get(slug))
        category = classify(step, error)
        out.append({
            "slug": slug,
            "failed_step": step,
            "category": category,
            "suggested_action": SUGGESTED_ACTION[category],
            "error": (error or "")[:1500],
            "error_urls": _urls(error),
            # Se reescribe en cada fallo: es el último fallo, no la entrada en la cola.
            "last_failure_at": failed_at.isoformat() if failed_at else None,
            "last_ingest_at": last.isoformat() if last else None,
            "days_without_data": round((now - last).total_seconds() / 86400, 1) if last else None,
            "manifest": _manifest_info(slug),
        })
    # Más tiempo sin datos frescos primero; nunca ingestados delante.
    out.sort(key=lambda e: (e["last_ingest_at"] is not None, e["last_ingest_at"] or "", e["slug"]))
    return out


def summarize(entries: list[dict[str, Any]]) -> dict[str, Any]:
    by_cat: dict[str, int] = {}
    for e in entries:
        by_cat[e["category"]] = by_cat.get(e["category"], 0) + 1
    return {"total": len(entries), "by_category": by_cat, "entries": entries}


def _db_url() -> str:
    url = os.environ.get(READONLY_ENV)
    if url:
        return url
    from ingest import available, pg_url

    if not available():
        raise RuntimeError(f"Falta {READONLY_ENV} (o SUPABASE_DB_URL/DATABASE_URL en local)")
    return pg_url()


def _connect():
    import psycopg2

    return psycopg2.connect(_db_url(), connect_timeout=15)


def fetch(conn) -> tuple[list[tuple], dict[str, datetime]]:
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT slug, failed_step, error, created_at FROM {SCHEMA}.municipio_dead_letter ORDER BY slug"
        )
        rows = [tuple(r) for r in cur.fetchall()]
        last: dict[str, datetime] = {}
        if rows:
            cur.execute(
                f"SELECT slug, last_ingest_at FROM {SCHEMA}.municipio WHERE slug = ANY(%s) AND last_ingest_at IS NOT NULL",
                ([r[0] for r in rows],),
            )
            last = {str(s): ts for s, ts in cur.fetchall() if s and ts}
    return rows, last


def list_payload(conn=None) -> dict[str, Any]:
    owned = conn is None
    conn = conn or _connect()
    try:
        rows, last = fetch(conn)
    finally:
        if owned:
            conn.rollback()
            conn.close()
    return summarize(build_entries(rows, last))
