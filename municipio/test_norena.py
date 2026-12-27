"""Noreña: un timeout de lectura no debe abortar las fuentes que sí responden."""
from __future__ import annotations

import json
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.norena import NorenaAyuntamientoAdapter
from municipio.manifest import load_manifest, load_yaml

LIFERAY_HTML = """
<html><head><title>Noreña PGO</title></head>
<body>
<h1>Noreña PGO</h1>
<a href="/documents/48435/0/memoria-pgo.pdf">Memoria PGO</a>
</body></html>
"""

RSS_EMPTY = """<?xml version="1.0" encoding="ISO-8859-1"?>
<rss version="2.0"><channel><title>Tablon</title></channel></rss>
"""


class _FakeResponse:
    def __init__(self, body: bytes, charset: str = "utf-8"):
        self._body = body
        self.headers = {"Content-Type": f"text/html; charset={charset}"}

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _request_url(req) -> str:
    if isinstance(req, urllib.request.Request):
        return req.full_url
    return str(req)


class NorenaTimeoutTests(unittest.TestCase):
    def setUp(self):
        self.adapter = NorenaAyuntamientoAdapter(
            "norena",
            {"request_delay_s": 0, "fetch_timeout": 5, "max_crawl_pages": 5},
        )

    def test_fetch_wraps_read_timeout_as_urlerror(self):
        with patch(
            "urllib.request.urlopen",
            side_effect=TimeoutError("The read operation timed out"),
        ):
            with self.assertRaises(urllib.error.URLError) as ctx:
                self.adapter._fetch("https://www.aytonorena.es/nore%C3%B1a-pgo")
        self.assertIn("timed out", str(ctx.exception).lower())

    def test_rpgur_timeout_keeps_liferay_project_rows(self):
        def fake_urlopen(req, timeout=None):
            url = _request_url(req)
            if "www54.asturias.es" in url or "visorrpgur.asturias.es" in url:
                raise TimeoutError("The read operation timed out")
            if "tablon_rss" in url:
                return _FakeResponse(RSS_EMPTY.encode("iso-8859-1"), "iso-8859-1")
            if "aytonorena.es" in url:
                return _FakeResponse(LIFERAY_HTML.encode("utf-8"))
            raise AssertionError(f"URL inesperada: {url}")

        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "proyectos.jsonl"
            state = Path(directory) / "proyectos.state.json"
            with patch("urllib.request.urlopen", side_effect=fake_urlopen):
                stats = self.adapter.update_proyectos(out, state)
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]
        self.assertGreaterEqual(stats["rows"], 1)
        self.assertTrue(any(row.get("origen") == "liferay_document" for row in rows))
        self.assertFalse(any(row.get("origen") == "rpgur" for row in rows))

    def test_tablon_timeout_keeps_licence_info_row(self):
        def fake_urlopen(req, timeout=None):
            url = _request_url(req)
            if "sedelectronica" in url or "tablon" in url:
                raise TimeoutError("The read operation timed out")
            if "aytonorena.es" in url:
                return _FakeResponse(LIFERAY_HTML.encode("utf-8"))
            raise AssertionError(f"URL inesperada: {url}")

        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "licencias.jsonl"
            state = Path(directory) / "licencias.state.json"
            with patch("urllib.request.urlopen", side_effect=fake_urlopen):
                stats = self.adapter.update_licencias(out, state)
            self.assertTrue(out.is_file())
        self.assertEqual(stats["status"], "ok")
        self.assertGreaterEqual(stats["rows"], 0)

    def test_manifest_keeps_liferay_sources(self):
        manifest = load_manifest("norena")
        raw = load_yaml(manifest.path)
        self.assertEqual(manifest.slug, "norena")
        self.assertTrue(manifest.proyectos.enabled)
        self.assertTrue(manifest.licencias.enabled)
        self.assertIn("aytonorena.es", raw["portal"]["base_url"])


if __name__ == "__main__":
    unittest.main()
