import contextlib
import io
import json
import unittest
from datetime import UTC, datetime
from unittest.mock import patch

from municipio import dlq
from municipio.cli import main


class ClassifyTest(unittest.TestCase):
    def test_categories(self):
        cases = {
            ("schedule_timeout", "proceso superó 30 min"): "timeout",
            ("proyectos_update", "municipio_timeout: oviedo exceeded 1800 seconds (geocode)"): "timeout",
            ("proyectos_update", "https://x: timeout after 3 attempts (60s per attempt)"): "network",
            ("proyectos_update", "HTTPSConnectionPool: Read timed out. (read timeout=30)"): "network",
            ("sync_supabase", "canceling statement due to statement timeout"): "database",
            ("sync_supabase", "server closed the connection unexpectedly"): "database",
            ("sync_supabase", "cannot execute INSERT in a read-only transaction"): "database",
            ("sync_supabase", "SSL SYSCALL error: EOF detected"): "database",
            ("schedule_timeout", "municipio_timeout: x exceeded 1800 seconds (sync_supabase)"): "database",
            ("sync_supabase", 'null value in column "fecha" violates not-null constraint'): "data",
            ("sync_supabase", 'invalid input syntax for type date: "31/02/2024"'): "data",
            ("empty_output", "empty_output: sin filas"): "empty_output",
            ("licencias_update", "HTTP Error 503: Service Unavailable"): "http_server",
            ("licencias_update", "429 Client Error: Too Many Requests"): "http_server",
            ("licencias_update", "HTTP Error 404: Not Found"): "http_client",
            ("licencias_update", "403 Client Error: Forbidden for url"): "http_client",
            ("proyectos_update", "Connection reset by peer"): "network",
            ("proyectos_update", "list index out of range"): "code",
            ("proyectos_update", "'NoneType' object has no attribute 'text'"): "code",
            ("proyectos_update", "algo raro"): "unknown",
        }
        for (step, error), expected in cases.items():
            with self.subTest(step=step, error=error):
                self.assertEqual(dlq.classify(step, error), expected)

    def test_numbers_in_urls_or_text_are_not_http_codes(self):
        self.assertEqual(dlq.classify("proyectos_update", "fallo en https://sede.x.es/tablon?pagina=1429"), "unknown")
        self.assertEqual(dlq.classify("proyectos_update", "más de 500 registros sin fecha"), "unknown")
        self.assertEqual(dlq.classify("enrich_geometry", "Element missing in https://x.es/?id=4291"), "unknown")

    def test_every_category_has_action(self):
        for name, _ in dlq._CATEGORIES:
            self.assertIn(name, dlq.SUGGESTED_ACTION)
        for name in ("unknown", "database", "data"):
            self.assertIn(name, dlq.SUGGESTED_ACTION)


class BuildEntriesTest(unittest.TestCase):
    def test_entry_shape_and_order(self):
        now = datetime(2026, 12, 13, tzinfo=UTC)
        rows = [
            ("oviedo", "proyectos_update", "https://www54.asturias.es/rpgur?x=1: timeout after 3 attempts",
             datetime(2026, 12, 10)),
            ("no-existe", "schedule_timeout", "timeout", datetime(2026, 12, 1, tzinfo=UTC)),
            ("getafe", "schedule_timeout", "timeout", datetime(2026, 12, 1, tzinfo=UTC)),
        ]
        last = {"oviedo": datetime(2026, 11, 1, tzinfo=UTC), "getafe": datetime(2026, 12, 3)}
        entries = dlq.build_entries(rows, last, now=now)
        self.assertEqual([e["slug"] for e in entries], ["no-existe", "oviedo", "getafe"])
        oviedo = entries[1]
        self.assertEqual(oviedo["category"], "network")
        self.assertEqual(oviedo["days_without_data"], 42.0)
        self.assertEqual(oviedo["last_failure_at"], "2026-12-10T00:00:00+00:00")
        self.assertEqual(oviedo["error_urls"], ["https://www54.asturias.es/rpgur?x=1"])
        self.assertTrue(oviedo["manifest"]["exists"])
        self.assertEqual(oviedo["manifest"]["adapter_path"], "municipio/adapters/oviedo.py")
        self.assertFalse(entries[0]["manifest"]["exists"])


class TestCandidatesTest(unittest.TestCase):
    def test_other_municipio_tests_are_excluded(self):
        self.assertEqual(dlq._manifest_info("alameda")["test_candidates"], ["municipio/test_alameda.py"])
        self.assertEqual(dlq._manifest_info("oviedo")["test_candidates"], ["municipio/test_oviedo_sources.py"])


class ConnectionTest(unittest.TestCase):
    def test_readonly_url_wins(self):
        with patch.dict("os.environ", {"DLQ_READONLY_DB_URL": "postgres://ro", "SUPABASE_DB_URL": "postgres://rw"}):
            self.assertEqual(dlq._db_url(), "postgres://ro")


class CliTest(unittest.TestCase):
    def test_filters_by_slug_and_recounts(self):
        payload = dlq.summarize([{"slug": "a", "category": "code"}, {"slug": "b", "category": "network"}])
        out = io.StringIO()
        with patch("municipio.dlq.list_payload", return_value=payload), contextlib.redirect_stdout(out):
            self.assertEqual(main(["dlq", "list", "-m", "b"]), 0)
        data = json.loads(out.getvalue())
        self.assertEqual([e["slug"] for e in data["entries"]], ["b"])
        self.assertEqual((data["total"], data["by_category"]), (1, {"network": 1}))

    def test_db_error_returns_nonzero(self):
        err = io.StringIO()
        with patch("municipio.dlq.list_payload", side_effect=OSError("pooler down")), \
                contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["dlq", "list"]), 2)
        self.assertIn("pooler down", err.getvalue())


if __name__ == "__main__":
    unittest.main()
