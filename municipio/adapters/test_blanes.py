import unittest
import urllib.error
from unittest.mock import patch

from municipio.adapters.blanes import (
    APEX_BASE,
    WEB_BASE,
    BlanesAyuntamientoAdapter,
    rewrite_municipal_host,
)

PROJECTES_HTML = """
<div id="columna1">
<h2>Projecte executiu de millora del paviment del carrer Nou de Blanes</h2>
<p><a href="/oiapdocs.nsf/doc/$FILE/Projecte.pdf">PDF</a></p>
</div>
<div id="columna2"></div>
"""


class _FakeResponse:
    def __init__(self, body: str):
        self._body = body.encode("latin-1")
        self.headers = self

    def get_content_charset(self):
        return "latin-1"

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class BlanesHostFallbackTests(unittest.TestCase):
    def test_rewrite_keeps_path_and_ignores_other_hosts(self):
        self.assertEqual(
            rewrite_municipal_host(
                "https://www.blanes.cat/docweb/urbanisme.planejament",
                "blanes.cat",
            ),
            "https://blanes.cat/docweb/urbanisme.planejament",
        )
        sede = "https://seu.blanes.cat/sta/CarpetaPublic/doEvent?APP_CODE=STA"
        self.assertEqual(rewrite_municipal_host(sede, "blanes.cat"), sede)

    def test_www_tls_failure_reads_apex_inventory(self):
        adapter = BlanesAyuntamientoAdapter(
            "blanes",
            {"request_delay_s": 0, "user_agent": "test-blanes"},
        )

        def fake_urlopen(req, timeout=90):
            url = req.full_url
            if url.startswith(WEB_BASE):
                raise urllib.error.URLError("TLS handshake failed")
            if url.startswith(APEX_BASE):
                return _FakeResponse(PROJECTES_HTML)
            raise AssertionError(url)

        with patch("municipio.adapters.blanes.urllib.request.urlopen", side_effect=fake_urlopen), patch(
            "municipio.adapters.blanes.time.sleep"
        ):
            rows = adapter._collect_projectes_aprovats()

        self.assertEqual(adapter.web_base, APEX_BASE)
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["url"].startswith(APEX_BASE + "/"))
        self.assertIn("Projecte.pdf", rows[0]["url"])
        self.assertEqual(rows[0]["origen"], "projectes_aprovats")

    def test_www_success_keeps_www_urls(self):
        adapter = BlanesAyuntamientoAdapter(
            "blanes",
            {"request_delay_s": 0, "user_agent": "test-blanes"},
        )

        def fake_urlopen(req, timeout=90):
            url = req.full_url
            if url.startswith(WEB_BASE):
                return _FakeResponse(PROJECTES_HTML)
            raise AssertionError(url)

        with patch("municipio.adapters.blanes.urllib.request.urlopen", side_effect=fake_urlopen), patch(
            "municipio.adapters.blanes.time.sleep"
        ):
            rows = adapter._collect_projectes_aprovats()

        self.assertEqual(adapter.web_base, WEB_BASE)
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["url"].startswith(WEB_BASE + "/"))
