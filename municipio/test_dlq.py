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
            ("proyectos_update", "https://x: timeout after 3 attempts (60s per attempt)"): "timeout",
            ("sync_supabase", "canceling statement due to statement timeout"): "database",
            ("empty_output", "empty_output: sin filas"): "empty_output",
            ("licencias_update", "HTTP Error 503: Service Unavailable"): "http_server",
            ("licencias_update", "HTTP Error 404: Not Found"): "http_client",
            ("proyectos_update", "Connection reset by peer"): "network",
            ("proyectos_update", "KeyError: 'fecha'"): "code",
            ("proyectos_update", "algo raro"): "unknown",
        }
        for (step, error), expected in cases.items():
            with self.subTest(step=step, error=error):
                self.assertEqual(dlq.classify(step, error), expected)

    def test_every_category_has_action(self):
        for name, _ in dlq._CATEGORIES:
            self.assertIn(name, dlq.SUGGESTED_ACTION)
        self.assertIn("unknown", dlq.SUGGESTED_ACTION)


class BuildEntriesTest(unittest.TestCase):
    def test_entry_shape_and_order(self):
        now = datetime(2026, 12, 13, tzinfo=UTC)
        rows = [
            ("oviedo", "proyectos_update", "https://www54.asturias.es/rpgur?x=1: timeout after 3 attempts",
             datetime(2026, 12, 10)),
            ("no-existe", "schedule_timeout", "timeout", datetime(2026, 12, 1, tzinfo=UTC)),
        ]
        entries = dlq.build_entries(rows, {"oviedo": datetime(2026, 11, 1, tzinfo=UTC)}, now=now)
        self.assertEqual([e["slug"] for e in entries], ["no-existe", "oviedo"])
        oviedo = entries[1]
        self.assertEqual(oviedo["category"], "timeout")
        self.assertEqual(oviedo["parked_days"], 3.0)
        self.assertEqual(oviedo["error_urls"], ["https://www54.asturias.es/rpgur?x=1"])
        self.assertTrue(oviedo["manifest"]["exists"])
        self.assertEqual(oviedo["manifest"]["adapter_path"], "municipio/adapters/oviedo.py")
        self.assertFalse(entries[0]["manifest"]["exists"])


class CliTest(unittest.TestCase):
    def test_filters_by_slug(self):
        payload = {"total": 2, "by_category": {}, "entries": [{"slug": "a"}, {"slug": "b"}]}
        out = io.StringIO()
        with patch("municipio.dlq.list_payload", return_value=payload), contextlib.redirect_stdout(out):
            self.assertEqual(main(["dlq", "list", "-m", "b"]), 0)
        self.assertEqual([e["slug"] for e in json.loads(out.getvalue())["entries"]], ["b"])


if __name__ == "__main__":
    unittest.main()
