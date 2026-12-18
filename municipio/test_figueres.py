from __future__ import annotations

import unittest
from pathlib import Path
from unittest import mock

from municipio.adapters.figueres import DEFAULT_USER_AGENT, FigueresAyuntamientoAdapter
from municipio.manifest import MUNICIPIOS_DIR, load_yaml
from municipio.onboarding_snapshot import reviewed_records


PAGE = """<html><head>
<meta name="DC.date.modified" content="2024-03-15T10:00:00">
</head><body>
<h1>Modificació puntual del POUM al sector nord</h1>
<a href="/docs/mp-poum.pdf">Memòria</a>
</body></html>"""


class FigueresUserAgentTests(unittest.TestCase):
    def test_manifest_user_agent_passes_cloudfront(self) -> None:
        raw = load_yaml(MUNICIPIOS_DIR / "figueres" / "manifest.yaml")
        ua = raw["portal"]["config"]["user_agent"]
        self.assertTrue(ua.startswith("Mozilla/5.0"))
        self.assertIn("poc-bocm-figueres", ua)

    def test_fetch_sends_mozilla_user_agent(self) -> None:
        adapter = FigueresAyuntamientoAdapter("figueres", {"request_delay_s": 0})
        captured: dict[str, str] = {}

        class _Resp:
            headers = type("H", (), {"get_content_charset": lambda self: "utf-8"})()

            def read(self) -> bytes:
                return b"<html></html>"

            def __enter__(self) -> "_Resp":
                return self

            def __exit__(self, *args: object) -> bool:
                return False

        def urlopen(req, timeout=0):
            captured["ua"] = req.get_header("User-agent")
            return _Resp()

        with mock.patch("municipio.adapters.figueres.urllib.request.urlopen", urlopen):
            adapter._fetch("https://www.figueres.cat/temes/urbanisme/planejament-urbanistic")
        self.assertEqual(captured["ua"], DEFAULT_USER_AGENT)
        self.assertTrue(captured["ua"].startswith("Mozilla/5.0"))

    def test_planejament_page_survives_review(self) -> None:
        adapter = FigueresAyuntamientoAdapter("figueres", {"request_delay_s": 0})
        adapter._fetch = lambda url, timeout=None: PAGE  # type: ignore[method-assign]
        url = (
            "https://www.figueres.cat/temes/urbanisme/"
            "planejament-urbanistic/modificacio-poum-sector-nord"
        )
        rec = adapter._parse_project_page(url)
        self.assertIsNotNone(rec)
        assert rec is not None
        self.assertEqual(rec["fecha"], "2024-03-15")
        self.assertEqual(rec["origen"], "plone_planejament")
        self.assertTrue(rec["documento_url"].endswith("/docs/mp-poum.pdf"))
        kept = reviewed_records(Path("proyectos.jsonl"), [rec])
        self.assertEqual(len(kept), 1)
