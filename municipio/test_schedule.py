"""Pruebas del due-queue de scrapers (sin red ni DB)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import multiprocessing
import os
import signal
import time
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from municipio.schedule import EMPTY_OUTPUT_REASON, _run_bounded, due_plan, run_due, shard_of


NOW = datetime(2026, 8, 19, 12, 0, tzinfo=UTC)


class DuePlanTest(TestCase):
    def test_reports_failed_queue_release_after_ingest(self) -> None:
        plan = due_plan(slugs=["oviedo"], timestamps={}, dead_letters={"oviedo"}, now=NOW, force=True)
        with patch("municipio.schedule.due_plan", return_value=plan), patch(
            "municipio.schedule._run_bounded",
            return_value={"steps": {"sync_supabase": {"status": "ok"}}},
        ), patch("ingest.release_dead_letter", side_effect=RuntimeError("not released")):
            result = run_due(force=True)
        self.assertEqual((result["ok"], result["failed"]), (0, 1))
        self.assertEqual(result["results"][0]["dead_letter_error"], "not released")

    def test_forced_recovery_requires_a_successful_ingest(self) -> None:
        plan = due_plan(slugs=["oviedo"], timestamps={}, dead_letters={"oviedo"}, now=NOW, force=True)
        with patch("municipio.schedule.due_plan", return_value=plan), patch(
            "municipio.schedule._run_bounded",
            return_value={"steps": {"sync_supabase": {"status": "skipped", "reason": "sin datos"}}},
        ), patch("ingest.release_dead_letter") as release:
            result = run_due(force=True)
        self.assertEqual((result["ok"], result["failed"]), (0, 1))
        self.assertEqual(result["results"][0]["steps"]["sync_supabase"]["error"], "sin datos")
        release.assert_not_called()

    def test_empty_output_fails_and_parks_instead_of_reporting_ok(self) -> None:
        plan = due_plan(slugs=["irun", "leon"], timestamps={}, dead_letters=set(), now=NOW)
        empty = {"steps": {
            "proyectos_update": {"status": "ok", "rows": 0},
            "sync_supabase": {"status": "skipped", "reason": EMPTY_OUTPUT_REASON},
        }}
        with patch("municipio.schedule.due_plan", return_value=plan), patch(
            "municipio.schedule._run_bounded",
            side_effect=[empty, {"steps": {"sync_supabase": {"status": "ok"}}}],
        ), patch("ingest.park_dead_letter") as park, patch("ingest.release_dead_letter") as release:
            result = run_due()
        self.assertEqual((result["ok"], result["failed"], result["status"]), (1, 1, "partial"))
        row = result["results"][0]
        self.assertEqual((row["slug"], row["ok"], row["failed_steps"]), ("irun", False, ["sync_supabase"]))
        self.assertEqual(row["retry"], "dead_letter")
        park.assert_called_once()
        self.assertEqual(park.call_args.args, ("irun",))
        self.assertEqual(park.call_args.kwargs["step"], "empty_output")
        release.assert_called_once_with("leon")

    def test_empty_output_reports_failure_to_park(self) -> None:
        plan = due_plan(slugs=["irun"], timestamps={}, dead_letters=set(), now=NOW)
        empty = {"steps": {"sync_supabase": {"status": "skipped", "reason": EMPTY_OUTPUT_REASON}}}
        with patch("municipio.schedule.due_plan", return_value=plan), patch(
            "municipio.schedule._run_bounded", return_value=empty,
        ), patch("ingest.park_dead_letter", side_effect=RuntimeError("DB unavailable")):
            result = run_due()
        self.assertEqual(result["failed"], 1)
        self.assertEqual(result["results"][0]["dead_letter_error"], "DB unavailable")

    def test_missing_database_url_skip_is_not_an_empty_output_failure(self) -> None:
        plan = due_plan(slugs=["leon"], timestamps={}, dead_letters=set(), now=NOW)
        with patch("municipio.schedule.due_plan", return_value=plan), patch(
            "municipio.schedule._run_bounded",
            return_value={"steps": {"sync_supabase": {"status": "skipped", "reason": "sin SUPABASE_DB_URL"}}},
        ), patch("ingest.park_dead_letter") as park, patch("ingest.release_dead_letter"):
            result = run_due()
        self.assertEqual((result["ok"], result["failed"]), (1, 0))
        park.assert_not_called()

    def test_shards_partition_the_queue_without_overlap(self) -> None:
        slugs = [f"municipio-{i}" for i in range(200)]
        picked: list[str] = []
        for shard in range(4):
            with patch("municipio.schedule.list_manifest_slugs", return_value=slugs), patch(
                "municipio.schedule._schedule_config", return_value={}
            ):
                plan = due_plan(timestamps={}, dead_letters=set(), now=NOW, limit=1000, shard=shard, shards=4)
            names = [row["slug"] for row in plan["picked"]]
            self.assertTrue(names, f"shard {shard} vacío")
            self.assertTrue(all(shard_of(name, 4) == shard for name in names))
            picked.extend(names)
        self.assertEqual(sorted(picked), sorted(slugs))

    def test_explicit_slugs_are_not_sharded(self) -> None:
        with patch("municipio.schedule._schedule_config", return_value={}):
            plan = due_plan(slugs=["oviedo", "leon"], timestamps={}, dead_letters=set(), now=NOW, shard=3, shards=4)
        self.assertEqual({row["slug"] for row in plan["picked"]}, {"oviedo", "leon"})

    def test_invalid_shard_rejected(self) -> None:
        for shard, shards in ((4, 4), (-1, 4), (0, 0)):
            with self.subTest(shard=shard, shards=shards), self.assertRaises(ValueError):
                due_plan(slugs=["leon"], timestamps={}, dead_letters=set(), now=NOW, shard=shard, shards=shards)

    def test_cli_passes_shard(self) -> None:
        from municipio.cli import main
        with patch("municipio.schedule.run_due", return_value={"failed": 0}) as runner:
            self.assertEqual(main(["schedule", "run", "--shard", "2", "--shards", "4", "--dry-run"]), 0)
        self.assertEqual((runner.call_args.kwargs["shard"], runner.call_args.kwargs["shards"]), (2, 4))

    def test_failed_refresh_remains_partial_and_next_municipio_runs(self) -> None:
        plan = due_plan(slugs=["oviedo", "leon"], timestamps={}, dead_letters=set(), now=NOW)
        error = "https://example.org/urbanismo: timeout after 3 attempts"
        with patch("municipio.schedule.due_plan", return_value=plan), patch(
            "municipio.schedule.load_manifest"
        ), patch("municipio.schedule._run_bounded", side_effect=[
            {"steps": {"proyectos_update": {"error": error, "type": "TimeoutError"}}},
            {"steps": {"proyectos_update": {"rows": 1}}},
        ]), patch("ingest.release_dead_letter"):
            result = run_due()
        self.assertEqual(result["status"], "partial")
        self.assertEqual((result["ok"], result["failed"]), (1, 1))
        self.assertEqual(result["results"][0]["steps"]["proyectos_update"]["error"], error)
        self.assertTrue(result["results"][1]["ok"])

    def test_real_timeout_stops_worker_parks_municipio_and_continues(self) -> None:
        plan = due_plan(slugs=["oviedo", "leon"], timestamps={}, dead_letters=set(), now=NOW)
        children = {child.pid for child in multiprocessing.active_children()}

        def runner(manifest, step, *, on_step):
            on_step("proyectos_update")
            if manifest.slug == "oviedo":
                time.sleep(60)
            return {"steps": {"proyectos_update": {"rows": 1}}}

        with patch("municipio.schedule.due_plan", return_value=plan), patch(
            "municipio.schedule.load_manifest", side_effect=lambda slug: SimpleNamespace(slug=slug)
        ), patch("municipio.schedule.run", side_effect=runner), patch(
            "ingest.park_dead_letter"
        ) as park, patch("ingest.release_dead_letter") as release:
            result = run_due(timeout_seconds=.2)
        park.assert_called_once()
        self.assertEqual(park.call_args.args, ("oviedo",))
        self.assertEqual(park.call_args.kwargs["step"], "schedule_timeout")
        self.assertIn("0.2 seconds", park.call_args.kwargs["error"])
        self.assertIn("(proyectos_update)", park.call_args.kwargs["error"])
        self.assertEqual(result["results"][0]["retry"], "dead_letter")
        self.assertEqual((result["ok"], result["failed"], result["status"]), (1, 1, "partial"))
        release.assert_called_once_with("leon")
        self.assertEqual({child.pid for child in multiprocessing.active_children()}, children)

    def test_worker_ignoring_termination_is_killed(self) -> None:
        def stubborn(*args, **kwargs):
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
            time.sleep(60)
        with patch("municipio.schedule.load_manifest"), patch("municipio.schedule.run", side_effect=stubborn):
            with self.assertRaisesRegex(TimeoutError, "municipio_timeout"):
                _run_bounded("oviedo", "update", .2)

    def test_worker_crash_does_not_report_success(self) -> None:
        with patch("municipio.schedule.load_manifest"), patch(
            "municipio.schedule.run", side_effect=lambda *args, **kwargs: os._exit(7)
        ):
            with self.assertRaisesRegex(RuntimeError, "municipio_worker_exit: oviedo: 7"):
                _run_bounded("oviedo", "update", 5)

    def test_dlq_failure_is_reported_and_next_municipio_runs(self) -> None:
        plan = due_plan(slugs=["oviedo", "leon"], timestamps={}, dead_letters=set(), now=NOW)
        with patch("municipio.schedule.due_plan", return_value=plan), patch(
            "municipio.schedule._run_bounded", side_effect=[TimeoutError("municipio_timeout"), {"steps": {}}]
        ), patch("ingest.park_dead_letter", side_effect=RuntimeError("DB unavailable")), patch("ingest.release_dead_letter"):
            result = run_due()
        self.assertEqual(result["results"][0]["dead_letter_error"], "DB unavailable")
        self.assertNotIn("retry", result["results"][0])
        self.assertEqual((result["ok"], result["failed"]), (1, 1))

    def test_reports_failure_to_park_an_ingest_error(self) -> None:
        plan = due_plan(slugs=["ontinyent"], timestamps={}, dead_letters={"ontinyent"}, now=NOW, force=True)
        worker_result = {
            "steps": {"sync_supabase": {"error": "connection interrupted", "type": "OperationalError"}},
            "dead_letter_error": "database unavailable",
        }
        with patch("municipio.schedule.due_plan", return_value=plan), patch(
            "municipio.schedule._run_bounded", return_value=worker_result,
        ), patch("ingest.release_dead_letter") as release:
            result = run_due(force=True)
        row = result["results"][0]
        self.assertEqual(row["failed_steps"], ["sync_supabase"])
        self.assertEqual(row["steps"]["sync_supabase"]["error"], "connection interrupted")
        self.assertEqual(row["dead_letter_error"], "database unavailable")
        release.assert_not_called()

    def test_invalid_timeout_rejected_before_planning(self) -> None:
        for value in (0, -1, float("inf"), float("nan")):
            with self.subTest(value=value), patch("municipio.schedule.due_plan") as plan:
                with self.assertRaises(ValueError):
                    run_due(timeout_seconds=value)
                plan.assert_not_called()

    def test_cli_converts_timeout_minutes_to_seconds(self) -> None:
        from municipio.cli import main
        with patch("municipio.schedule.run_due", return_value={"failed": 0}) as runner:
            self.assertEqual(main(["schedule", "run", "--timeout-minutes", "12.5", "--dry-run"]), 0)
        self.assertEqual(runner.call_args.kwargs["timeout_seconds"], 750)

    def test_never_ingested_comes_first(self) -> None:
        plan = due_plan(
            interval_days=15,
            limit=2,
            slugs=["mostoles", "getafe", "alcala-de-henares"],
            timestamps={
                "mostoles": NOW - timedelta(days=2),
                "getafe": NOW - timedelta(days=20),
            },
            now=NOW,
            dead_letters=set(),
        )
        picked = [r["slug"] for r in plan["picked"]]
        self.assertEqual(picked, ["alcala-de-henares", "getafe"])
        self.assertEqual(plan["due_total"], 2)
        self.assertEqual(plan["fresh_total"], 1)
        self.assertTrue(any(s["slug"] == "madrid" for s in plan["skipped"]) or "madrid" not in picked)

    def test_madrid_skipped_unless_included(self) -> None:
        plan = due_plan(
            interval_days=15,
            limit=5,
            slugs=["madrid", "mostoles"],
            timestamps={},
            now=NOW,
            dead_letters=set(),
        )
        self.assertNotIn("madrid", [r["slug"] for r in plan["picked"]])
        forced = due_plan(
            interval_days=15,
            limit=5,
            slugs=["madrid", "mostoles"],
            timestamps={},
            now=NOW,
            include_madrid=True,
            dead_letters=set(),
        )
        self.assertIn("madrid", [r["slug"] for r in forced["picked"]])

    def test_fresh_not_picked(self) -> None:
        plan = due_plan(
            interval_days=15,
            limit=10,
            slugs=["mostoles"],
            timestamps={"mostoles": NOW - timedelta(days=1)},
            now=NOW,
            dead_letters=set(),
        )
        self.assertEqual(plan["picked"], [])
        self.assertEqual(plan["fresh_total"], 1)

    def test_force_ignores_timestamp(self) -> None:
        plan = due_plan(
            interval_days=15,
            limit=10,
            slugs=["mostoles"],
            timestamps={"mostoles": NOW - timedelta(days=1)},
            now=NOW,
            force=True,
            dead_letters=set(),
        )
        self.assertEqual([r["slug"] for r in plan["picked"]], ["mostoles"])

    def test_dead_letter_is_not_picked_unless_forced(self) -> None:
        plan = due_plan(
            interval_days=15,
            limit=5,
            slugs=["oviedo", "leon"],
            timestamps={},
            now=NOW,
            dead_letters={"oviedo"},
        )
        self.assertEqual([r["slug"] for r in plan["picked"]], ["leon"])
        self.assertEqual(plan["skipped"][0]["reason"], "dead_letter")
        forced = due_plan(
            interval_days=15,
            limit=5,
            slugs=["oviedo"],
            timestamps={},
            now=NOW,
            force=True,
            dead_letters={"oviedo"},
        )
        self.assertEqual([r["slug"] for r in forced["picked"]], ["oviedo"])


class RobustezTest(TestCase):
    """Reintento por red, límite por municipio, presupuesto y semáforo de la corrida."""

    OK = {"steps": {"sync_supabase": {"status": "ok"}}}

    def _plan(self, slugs):
        return due_plan(slugs=slugs, timestamps={}, dead_letters=set(), now=NOW)

    def test_network_error_of_source_is_retried_once(self) -> None:
        flaky = {"steps": {"proyectos_update": {"error": "IncompleteRead(0 bytes read)"}}}
        with patch("municipio.schedule.due_plan", return_value=self._plan(["oviedo"])), patch(
            "municipio.schedule._run_bounded", side_effect=[flaky, self.OK]
        ) as runner, patch("municipio.schedule._sleep") as sleep, patch("ingest.release_dead_letter"):
            result = run_due()
        self.assertEqual(runner.call_count, 2)
        sleep.assert_called_once()
        self.assertEqual((result["ok"], result["failed"]), (1, 0))
        self.assertTrue(result["results"][0]["retried"])

    def test_timeout_is_not_retried(self) -> None:
        with patch("municipio.schedule.due_plan", return_value=self._plan(["oviedo"])), patch(
            "municipio.schedule._run_bounded", side_effect=TimeoutError("municipio_timeout: oviedo exceeded 1800 seconds")
        ) as runner, patch("municipio.schedule._sleep"), patch("ingest.park_dead_letter"):
            result = run_due()
        self.assertEqual(runner.call_count, 1)
        self.assertEqual(result["failed"], 1)
        self.assertEqual(result["db_errors"], 0)

    def test_manifest_timeout_extends_but_is_capped(self) -> None:
        from municipio.schedule import MAX_TIMEOUT_SECONDS, municipio_timeout_seconds
        with patch("municipio.schedule._schedule_config", return_value={"timeout_minutes": 60}):
            self.assertEqual(municipio_timeout_seconds("valencia", 1800), 3600)
        with patch("municipio.schedule._schedule_config", return_value={"timeout_minutes": 500}):
            self.assertEqual(municipio_timeout_seconds("valencia", 1800), MAX_TIMEOUT_SECONDS)
        with patch("municipio.schedule._schedule_config", return_value={"timeout_minutes": 5}):
            self.assertEqual(municipio_timeout_seconds("valencia", 1800), 1800)
        with patch("municipio.schedule._schedule_config", return_value={}):
            self.assertEqual(municipio_timeout_seconds("leon", 1800), 1800)

    def test_municipio_that_does_not_fit_the_budget_is_deferred(self) -> None:
        with patch("municipio.schedule.due_plan", return_value=self._plan(["leon", "valencia"])), patch(
            "municipio.schedule._schedule_config",
            side_effect=lambda slug: {"timeout_minutes": 80} if slug == "valencia" else {},
        ), patch("municipio.schedule._run_bounded", return_value=self.OK) as runner, patch("ingest.release_dead_letter"):
            result = run_due(timeout_seconds=1800, budget_seconds=60 * 60)
        self.assertEqual(runner.call_count, 1)
        self.assertEqual(result["deferred"], ["valencia"])
        self.assertEqual(result["ok"], 1)

    def test_run_should_fail_only_on_db_errors_or_many_failures(self) -> None:
        from municipio.schedule import run_should_fail
        self.assertFalse(run_should_fail({"ok": 9, "failed": 1, "db_errors": 0}, 0.3))
        self.assertTrue(run_should_fail({"ok": 6, "failed": 4, "db_errors": 0}, 0.3))
        self.assertTrue(run_should_fail({"ok": 10, "failed": 0, "db_errors": 1}, 0.3))
        self.assertFalse(run_should_fail({"ok": 0, "failed": 0, "db_errors": 0}, 0.3))

    def test_cli_tolerates_isolated_failure_with_ratio(self) -> None:
        from municipio.cli import main
        payload = {"ok": 9, "failed": 1, "db_errors": 0, "results": [], "plan": {}}
        with patch("municipio.schedule.run_due", return_value=payload), patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GITHUB_STEP_SUMMARY", None)
            self.assertEqual(main(["schedule", "run", "--max-fail-ratio", "0.3"]), 0)
            self.assertEqual(main(["schedule", "run"]), 1)


class RevisionTest(TestCase):
    """Casos de la revisión: pocos municipios, errores de BD y slugs explícitos."""

    def _plan(self, slugs):
        return due_plan(slugs=slugs, timestamps={}, dead_letters=set(), now=NOW)

    def test_single_failed_municipio_is_not_red(self) -> None:
        from municipio.schedule import run_should_fail
        self.assertFalse(run_should_fail({"ok": 0, "failed": 1, "db_errors": 0}, 0.3))
        self.assertFalse(run_should_fail({"ok": 1, "failed": 1, "db_errors": 0}, 0.3))
        self.assertTrue(run_should_fail({"ok": 1, "failed": 2, "db_errors": 0}, 0.3))

    def test_supabase_step_failure_is_db_error_and_not_retried(self) -> None:
        failed_sync = {"steps": {"sync_supabase": {"error": "connection reset by peer", "type": "OperationalError"}}}
        with patch("municipio.schedule.due_plan", return_value=self._plan(["oviedo"])), patch(
            "municipio.schedule._run_bounded", return_value=failed_sync
        ) as runner, patch("municipio.schedule._sleep") as sleep:
            result = run_due()
        self.assertEqual(runner.call_count, 1)
        sleep.assert_not_called()
        self.assertEqual(result["db_errors"], 1)
        self.assertTrue(result["results"][0]["db_error"])

    def test_database_exception_from_worker_is_db_error(self) -> None:
        with patch("municipio.schedule.due_plan", return_value=self._plan(["oviedo"])), patch(
            "municipio.schedule._run_bounded",
            side_effect=RuntimeError("OperationalError: SSL SYSCALL error: Connection reset by peer"),
        ) as runner, patch("municipio.schedule._sleep"), patch("ingest.park_dead_letter"):
            result = run_due()
        self.assertEqual(runner.call_count, 1)
        self.assertEqual(result["db_errors"], 1)

    def test_queue_state_read_failure_counts_as_db_error(self) -> None:
        with patch("ingest.fetch_last_ingest_at", side_effect=RuntimeError("timeout")), patch(
            "ingest.fetch_dead_letter_slugs", return_value=set()
        ), patch("municipio.schedule.list_manifest_slugs", return_value=[]):
            result = run_due()
        self.assertEqual(result["db_errors"], 1)
        self.assertIn("last_ingest_at", result["load_errors"][0])

    def test_data_error_in_supabase_step_is_not_db_error(self) -> None:
        bad_data = {"steps": {"sync_supabase": {"error": "Expecting value: line 1", "type": "JSONDecodeError"}}}
        with patch("municipio.schedule.due_plan", return_value=self._plan(["oviedo"])), patch(
            "municipio.schedule._run_bounded", return_value=bad_data
        ):
            result = run_due()
        self.assertEqual((result["failed"], result["db_errors"]), (1, 0))

    def test_db_error_and_park_failure_count_once(self) -> None:
        with patch("municipio.schedule.due_plan", return_value=self._plan(["oviedo"])), patch(
            "municipio.schedule._run_bounded", side_effect=RuntimeError("OperationalError: server closed")
        ), patch("municipio.schedule._sleep"), patch("ingest.park_dead_letter", side_effect=RuntimeError("DB down")):
            result = run_due()
        self.assertEqual(result["db_errors"], 1)

    def test_timeout_during_supabase_write_is_db_error(self) -> None:
        with patch("municipio.schedule.due_plan", return_value=self._plan(["oviedo"])), patch(
            "municipio.schedule._run_bounded",
            side_effect=TimeoutError("municipio_timeout: oviedo exceeded 1800 seconds (sync_supabase)"),
        ), patch("ingest.park_dead_letter"):
            result = run_due()
        self.assertEqual(result["db_errors"], 1)

    def test_budget_reserves_retry_and_all_deferred_is_red(self) -> None:
        from municipio.schedule import run_should_fail
        with patch("municipio.schedule.due_plan", return_value=self._plan(["leon"])), patch(
            "municipio.schedule._run_bounded", return_value=self.OK if hasattr(self, "OK") else {"steps": {}}
        ) as runner:
            result = run_due(timeout_seconds=1800, budget_seconds=1800 + 60)
        runner.assert_not_called()
        self.assertEqual(result["deferred"], ["leon"])
        self.assertTrue(run_should_fail(result, 0.3))

    def test_manual_runs_are_strict(self) -> None:
        from municipio.schedule import run_should_fail
        self.assertTrue(run_should_fail({"ok": 0, "failed": 1, "db_errors": 0}, 0.3, strict=True))
        self.assertTrue(run_should_fail({"ok": 1, "failed": 0, "db_errors": 0, "deferred": ["cadiz"]}, 0.3, strict=True))
        self.assertFalse(run_should_fail({"ok": 1, "failed": 0, "db_errors": 0, "deferred": ["cadiz"]}, 0.3))
        self.assertTrue(run_should_fail({"ok": 0, "failed": 0, "db_errors": 2}, 1.0))

    def test_cli_applies_budget_and_strict_mode_with_explicit_slugs(self) -> None:
        from municipio.cli import main
        payload = {"ok": 0, "failed": 1, "db_errors": 0, "results": [], "plan": {}}
        with patch("municipio.schedule.run_due", return_value=payload) as runner, patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GITHUB_STEP_SUMMARY", None)
            self.assertEqual(main(["schedule", "run", "--municipio", "valencia", "--force",
                                   "--budget-minutes", "150", "--max-fail-ratio", "0.3"]), 1)
            self.assertEqual(runner.call_args.kwargs["budget_seconds"], 9000)
            self.assertEqual(main(["schedule", "run", "--max-fail-ratio", "0.3"]), 0)

    def test_global_timeout_above_cap_is_kept(self) -> None:
        from municipio.schedule import municipio_timeout_seconds
        with patch("municipio.schedule._schedule_config", return_value={"timeout_minutes": 75}):
            self.assertEqual(municipio_timeout_seconds("valencia", 120 * 60), 120 * 60)


class ClasificacionBDTest(TestCase):
    def test_db_error_classes_by_hierarchy(self) -> None:
        from municipio.schedule import _is_db_type_name
        for name in ("ConnectionFailure", "OutOfMemory", "TooManyConnections", "CannotConnectNow",
                     "InternalError_", "IdleInTransactionSessionTimeout", "QueryCanceled",
                     "ReadOnlySqlTransaction", "OperationalError", "InterfaceError"):
            self.assertTrue(_is_db_type_name(name), name)
        for name in ("DataError", "IntegrityError", "JSONDecodeError", "ValueError", "KeyError", ""):
            self.assertFalse(_is_db_type_name(name), name)

    def test_worker_text_classification(self) -> None:
        from municipio.schedule import _is_db_exception
        self.assertTrue(_is_db_exception(RuntimeError("ConnectionFailure: server closed the connection")))
        self.assertFalse(_is_db_exception(RuntimeError("ValueError: DatabaseError en el texto del portal")))

    def test_dry_run_with_queue_read_failure_exits_red(self) -> None:
        from municipio.cli import main
        with patch("municipio.schedule.run_due", return_value={"db_errors": 1, "dry_run": True}):
            self.assertEqual(main(["schedule", "run", "--dry-run"]), 1)
        with patch("municipio.schedule.run_due", return_value={"db_errors": 0, "dry_run": True}):
            self.assertEqual(main(["schedule", "run", "--dry-run"]), 0)
