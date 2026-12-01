"""Cadencia de scrapers municipales: due-queue sobre last_ingest_at.

No lanza los ~240 municipios de golpe (timeout de GitHub Actions y un fallo
bloquearía el resto). Un cron cada 4 horas elige los más viejos / nunca ingestados
y corre un lote.

Fuente del timestamp: homes.municipio.last_ingest_at (Supabase), no queue.yaml.
Madrid capital se excluye: tiene refresh-web-data.yml.
"""

from __future__ import annotations

import json
import math
import multiprocessing
import os
import signal
import sys
import tempfile
import time
import zlib
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from municipio.manifest import MUNICIPIOS_DIR, POC_ROOT, list_manifest_slugs, load_manifest, load_yaml
from municipio.orchestrator import run
from municipio.sync_supabase import retry_database_write

DB_DIR = POC_ROOT / "db"
if str(DB_DIR) not in sys.path:
    sys.path.insert(0, str(DB_DIR))

DEFAULT_INTERVAL_DAYS = 15
DEFAULT_LIMIT = 20
DEFAULT_STEP = "update"
DEFAULT_TIMEOUT_SECONDS = 30 * 60
SKIP_SLUGS = {"madrid"}
# Debe coincidir con db/ingest.py:sync_municipio_output cuando no hay filas.
EMPTY_OUTPUT_REASON = "sin datos en output/municipios"
EMPTY_OUTPUT_ERROR = "empty_output: el scraper no devolvió proyectos ni licencias"
# Límite propio por municipio (manifest: schedule.timeout_minutes), acotado.
MAX_TIMEOUT_SECONDS = 90 * 60
# Fallos de red de la web fuente que merecen un segundo intento en la misma corrida.
TRANSIENT_MARKERS = (
    "timed out", "timeout reading", "incompleteread", "remote end closed",
    "connection reset", "connection aborted", "connection refused", "temporarily unavailable",
    "http error 429", "http error 502", "http error 503", "http error 504",
    "name or service not known", "temporary failure in name resolution",
)
RETRY_WAIT_SECONDS = 45
# Solo se reintenta si el primer intento fue corto: no repetir scrapes largos.
RETRY_MAX_FIRST_ATTEMPT_SECONDS = 10 * 60
_sleep = time.sleep


def _run_worker(slug: str, step: str, result_path: str) -> None:
    # A separate process group also bounds subprocesses launched by adapters.
    os.setsid()
    phase_path = Path(result_path).with_suffix(".phase")

    def record_phase(name: str) -> None:
        phase_path.write_text(name, encoding="utf-8")
        print(f"  {slug}: {name}", flush=True)

    try:
        payload = {"result": run(load_manifest(slug), step, on_step=record_phase)}
    except Exception as exc:
        payload = {"error": f"{type(exc).__name__}: {exc}"}
    Path(result_path).write_text(json.dumps(payload, default=str), encoding="utf-8")


def _stop_worker(child) -> None:
    try:
        os.killpg(child.pid, signal.SIGTERM)
    except ProcessLookupError:
        child.terminate()
    child.join(2)
    # Kill remaining descendants even if the worker handled SIGTERM and exited.
    try:
        os.killpg(child.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    if child.is_alive():
        child.kill()
    child.join()


def _run_bounded(slug: str, step: str, timeout_seconds: float) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="municipio-result-") as tmp:
        result_path = Path(tmp) / "result.json"
        # The scheduler has no open DB connection here. Fork is supported by
        # the Linux Actions runner and keeps worker startup inexpensive.
        child = multiprocessing.get_context("fork").Process(
            target=_run_worker, args=(slug, step, str(result_path)),
        )
        try:
            child.start()
            child.join(timeout_seconds)
            if child.is_alive():
                _stop_worker(child)
                phase_path = result_path.with_suffix(".phase")
                phase = phase_path.read_text(encoding="utf-8") if phase_path.is_file() else ""
                raise TimeoutError(f"municipio_timeout: {slug} exceeded {timeout_seconds:g} seconds ({phase or step})")
            if child.exitcode != 0 or not result_path.is_file():
                raise RuntimeError(f"municipio_worker_exit: {slug}: {child.exitcode}")
            payload = json.loads(result_path.read_text(encoding="utf-8"))
            if "error" in payload:
                raise RuntimeError(payload["error"])
            return payload["result"]
        finally:
            if child.pid is not None:
                if child.is_alive():
                    _stop_worker(child)
                child.close()


def _parse_ts(raw: Any) -> datetime | None:
    if raw is None or raw == "":
        return None
    if isinstance(raw, datetime):
        ts = raw
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=UTC)
        return ts
    text = str(raw).strip()
    if not text:
        return None
    try:
        ts = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=UTC)
    return ts


def _schedule_config(slug: str) -> dict[str, Any]:
    path = MUNICIPIOS_DIR / slug / "manifest.yaml"
    if not path.is_file():
        return {}
    try:
        data = load_yaml(path)
    except Exception:
        return {}
    raw = data.get("schedule") or {}
    return dict(raw) if isinstance(raw, dict) else {}


def _truthy(val: Any, default: bool = True) -> bool:
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in ("1", "true", "yes", "sí", "si")


def _load_timestamps() -> dict[str, datetime]:
    try:
        from ingest import fetch_last_ingest_at
    except Exception:
        return {}
    try:
        return fetch_last_ingest_at()
    except Exception as exc:
        print(f"aviso schedule: no se pudo leer last_ingest_at ({exc})", flush=True)
        return {}


def _load_dead_letters() -> set[str]:
    try:
        from ingest import fetch_dead_letter_slugs
    except Exception:
        return set()
    try:
        return fetch_dead_letter_slugs()
    except Exception as exc:
        print(f"aviso schedule: no se pudo leer la dead letter ({exc})", flush=True)
        return set()


def _age_days(ts: datetime | None, *, now: datetime) -> float | None:
    if ts is None:
        return None
    return round((now - ts).total_seconds() / 86400.0, 2)


def due_plan(
    *,
    interval_days: int = DEFAULT_INTERVAL_DAYS,
    limit: int = DEFAULT_LIMIT,
    include_madrid: bool = False,
    slugs: list[str] | None = None,
    timestamps: dict[str, datetime] | None = None,
    now: datetime | None = None,
    force: bool = False,
    dead_letters: set[str] | None = None,
    shard: int = 0,
    shards: int = 1,
) -> dict[str, Any]:
    """Municipios a refrescar: nunca ingestados primero, luego los más viejos.

    Con ``shards > 1`` solo considera los slugs de la partición ``shard``
    (reparto estable por CRC32), para que varios trabajos en paralelo no se
    pisen. Con slugs explícitos no se reparte.
    """
    shards = int(shards)
    shard = int(shard)
    if shards < 1 or not 0 <= shard < shards:
        raise ValueError("shard debe estar entre 0 y shards-1, con shards >= 1")
    now = now or datetime.now(UTC)
    available = slugs or list_manifest_slugs()
    stamps = timestamps if timestamps is not None else _load_timestamps()
    dead = dead_letters if dead_letters is not None else _load_dead_letters()
    due: list[dict[str, Any]] = []
    fresh: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []

    for slug in available:
        if not slugs and shards > 1 and shard_of(slug, shards) != shard:
            continue
        cfg = _schedule_config(slug)
        enabled = _truthy(cfg.get("enabled"), default=True)
        force_madrid = slug == "madrid" and include_madrid
        if slug in SKIP_SLUGS and not force_madrid:
            skipped.append({"slug": slug, "reason": cfg.get("notes") or "madrid_own_workflow"})
            continue
        if not enabled and not force_madrid:
            skipped.append({"slug": slug, "reason": cfg.get("notes") or "schedule.enabled=false"})
            continue
        if slug in dead and not force:
            skipped.append({"slug": slug, "reason": "dead_letter"})
            continue
        interval = int(cfg.get("interval_days") or interval_days)
        ts = stamps.get(slug)
        age = _age_days(ts, now=now)
        row = {
            "slug": slug,
            "last_ingest_at": ts.isoformat() if ts else None,
            "age_days": age,
            "interval_days": interval,
        }
        cutoff = now - timedelta(days=interval)
        if force or ts is None or ts < cutoff:
            due.append(row)
        else:
            fresh.append(row)

    due.sort(key=lambda r: (r["last_ingest_at"] is not None, r["last_ingest_at"] or ""))
    picked = due[: max(0, int(limit))]
    return {
        "now": now.isoformat(),
        "interval_days": interval_days,
        "limit": limit,
        "shard": shard,
        "shards": shards,
        "manifests": len(available),
        "due_total": len(due),
        "fresh_total": len(fresh),
        "skipped": skipped,
        "picked": picked,
        "due_remaining": due[len(picked) :],
    }


def municipio_timeout_seconds(slug: str, default: float) -> float:
    """Límite del municipio: schedule.timeout_minutes del manifest o el general."""
    raw = _schedule_config(slug).get("timeout_minutes")
    try:
        own = float(raw) * 60 if raw not in (None, "") else 0.0
    except (TypeError, ValueError):
        own = 0.0
    if not math.isfinite(own) or own <= 0:
        return default
    return min(max(own, default), MAX_TIMEOUT_SECONDS)


def _is_transient(text: str) -> bool:
    low = text.lower()
    if "municipio_timeout" in low:
        return False
    return any(marker in low for marker in TRANSIENT_MARKERS)


def _result_error_text(result: dict[str, Any]) -> str:
    return " | ".join(
        str(payload.get("error"))
        for payload in (result.get("steps") or {}).values()
        if isinstance(payload, dict) and payload.get("error")
    )


def _attempt(slug: str, step: str, timeout_seconds: float) -> dict[str, Any]:
    """Un intento acotado y, si falla por red de la fuente, un segundo intento."""
    started = time.monotonic()
    try:
        result = _run_bounded(slug, step, timeout_seconds)
        error_text = _result_error_text(result) if _step_errors(result) else ""
        first_exc: Exception | None = None
    except Exception as exc:
        result, first_exc, error_text = {}, exc, str(exc)
    elapsed = time.monotonic() - started
    if not error_text or not _is_transient(error_text) or elapsed > RETRY_MAX_FIRST_ATTEMPT_SECONDS:
        if first_exc is not None:
            raise first_exc
        return result
    print(f"  RETRY {slug}: fallo de red de la fuente ({error_text[:160]})", flush=True)
    _sleep(RETRY_WAIT_SECONDS)
    result = _run_bounded(slug, step, timeout_seconds)
    result["retried"] = True
    return result


def shard_of(slug: str, shards: int) -> int:
    return zlib.crc32(slug.encode("utf-8")) % shards


def _step_errors(result: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for name, payload in (result.get("steps") or {}).items():
        if isinstance(payload, dict) and payload.get("error"):
            errors.append(name)
    return errors


def _step_summary(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return {"status": "ok"}
    if payload.get("error"):
        return {"error": payload.get("error"), "type": payload.get("type")}
    out = {k: payload[k] for k in ("status", "rows", "proyectos", "licencias", "anuncios", "truncated", "reason") if k in payload}
    return out or {"status": "ok"}


def run_due(
    *,
    interval_days: int = DEFAULT_INTERVAL_DAYS,
    limit: int = DEFAULT_LIMIT,
    step: str = DEFAULT_STEP,
    include_madrid: bool = False,
    slugs: list[str] | None = None,
    dry_run: bool = False,
    force: bool = False,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
    shard: int = 0,
    shards: int = 1,
    budget_seconds: float | None = None,
) -> dict[str, Any]:
    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be finite and greater than zero")
    started = time.monotonic()
    plan = due_plan(
        interval_days=interval_days,
        limit=limit,
        include_madrid=include_madrid,
        slugs=slugs,
        force=force,
        shard=shard,
        shards=shards,
    )
    out: dict[str, Any] = {
        "plan": {
            k: plan[k]
            for k in (
                "now",
                "interval_days",
                "limit",
                "shard",
                "shards",
                "manifests",
                "due_total",
                "fresh_total",
                "skipped",
                "picked",
            )
        },
        "step": step,
        "dry_run": dry_run,
        "timeout_seconds": timeout_seconds,
        "results": [],
        "ok": 0,
        "failed": 0,
        # Fallos al escribir en la base (cola de fallos): son los graves.
        "db_errors": 0,
        # Municipios que no cabían en el presupuesto: van en la siguiente corrida.
        "deferred": [],
    }
    if dry_run:
        out["status"] = "dry_run"
        return out

    for item in plan["picked"]:
        slug = item["slug"]
        own_timeout = municipio_timeout_seconds(slug, timeout_seconds)
        if budget_seconds is not None and time.monotonic() - started + own_timeout > budget_seconds:
            out["deferred"].append(slug)
            print(f"  DEFER {slug}: no cabe en el tiempo que queda de la corrida", flush=True)
            continue
        print(f"==> schedule {slug}", flush=True)
        try:
            result = _attempt(slug, step, own_timeout)
        except Exception as exc:
            row = {
                "slug": slug,
                "ok": False,
                "error": str(exc),
                "type": type(exc).__name__,
            }
            try:
                from ingest import park_dead_letter
                retry_database_write(
                    lambda: park_dead_letter(
                        slug, step="schedule_timeout" if isinstance(exc, TimeoutError) else step,
                        error=str(exc),
                    ),
                    slug=slug, operation="escritura de la cola de fallos",
                )
                row["retry"] = "dead_letter"
            except Exception as park_exc:
                row["dead_letter_error"] = str(park_exc)
                out["db_errors"] += 1
                print(f"  DLQ FAIL {slug}: {park_exc}", flush=True)
            out["results"].append(row)
            out["failed"] += 1
            print(f"  FAIL {slug}: {exc}", flush=True)
            continue
        errors = _step_errors(result)
        sync = result.get("steps", {}).get("sync_supabase")
        empty_output = (
            not errors
            and sync is not None
            and sync.get("status") == "skipped"
            and sync.get("reason") == EMPTY_OUTPUT_REASON
        )
        if empty_output:
            # Sin filas no se escribe last_ingest_at: sin esto el municipio
            # vuelve a la cabeza de la cola en cada corrida y se reporta OK.
            sync["error"] = EMPTY_OUTPUT_ERROR
            errors.append("sync_supabase")
            try:
                from ingest import park_dead_letter
                retry_database_write(
                    lambda: park_dead_letter(slug, step="empty_output", error=EMPTY_OUTPUT_ERROR),
                    slug=slug, operation="escritura de la cola de fallos",
                )
                result["retry"] = "dead_letter"
            except Exception as park_exc:
                result["dead_letter_error"] = str(park_exc)
        elif force and not errors and sync is not None and sync.get("status") != "ok":
            sync["error"] = sync.get("reason") or "Supabase no confirmó la ingesta"
            errors.append("sync_supabase")
        ok = not errors
        row = {
            "slug": slug,
            "ok": ok,
            "failed_steps": errors,
            "steps": {
                name: _step_summary(payload)
                for name, payload in (result.get("steps") or {}).items()
            },
        }
        if result.get("retry"):
            row["retry"] = result["retry"]
        if result.get("retried"):
            row["retried"] = True
        out["results"].append(row)
        if ok:
            try:
                from ingest import release_dead_letter
                retry_database_write(
                    lambda: release_dead_letter(slug),
                    slug=slug, operation="salida de la cola de fallos",
                )
            except Exception as exc:
                row.update(ok=False, dead_letter_error=str(exc))
                out["failed"] += 1
                out["db_errors"] += 1
                print(f"  DLQ FAIL {slug}: {exc}", flush=True)
                continue
            out["ok"] += 1
            print(f"  OK {slug}", flush=True)
        else:
            out["failed"] += 1
            if (park_error := result.get("dead_letter_error")):
                row["dead_letter_error"] = park_error
                out["db_errors"] += 1
                print(f"  DLQ FAIL {slug}: {park_error}", flush=True)
            print(f"  FAIL {slug}: {errors}", flush=True)

    out["status"] = "ok" if out["failed"] == 0 else "partial"
    return out


def run_should_fail(payload: dict[str, Any], max_fail_ratio: float) -> bool:
    """Rojo solo si falló la base o falló más de la proporción tolerada del lote.

    Que una web municipal caiga es normal: ese municipio queda aparcado o se
    reintenta en la siguiente corrida, y no debe poner en rojo todo el lote.
    """
    if payload.get("db_errors"):
        return True
    attempted = int(payload.get("ok", 0)) + int(payload.get("failed", 0))
    if not attempted:
        return False
    return int(payload.get("failed", 0)) / attempted > max_fail_ratio


def step_summary_markdown(payload: dict[str, Any]) -> str:
    lines = [
        f"**Refresh municipios** · shard {payload.get('plan', {}).get('shard', 0)}: "
        f"{payload.get('ok', 0)} bien, {payload.get('failed', 0)} con fallo, "
        f"{len(payload.get('deferred') or [])} aplazados, {payload.get('db_errors', 0)} errores de base de datos",
        "",
    ]
    for row in payload.get("results") or []:
        if row.get("ok"):
            continue
        reason = row.get("error") or ", ".join(row.get("failed_steps") or [])
        lines.append(f"- `{row.get('slug')}`: {str(reason)[:200]}")
    skipped = [s for s in payload.get("plan", {}).get("skipped") or [] if s.get("reason") == "dead_letter"]
    if skipped:
        lines.append(f"- En la cola de fallos (no se intentan): {', '.join(s['slug'] for s in skipped)}")
    return "\n".join(lines) + "\n"
