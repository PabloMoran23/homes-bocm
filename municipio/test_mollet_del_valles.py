from __future__ import annotations

import unittest
from unittest import mock

from municipio.adapters.mollet_del_valles import (
    DEFAULT_USER_AGENT,
    MolletDelVallesAyuntamientoAdapter,
)
from municipio.manifest import MUNICIPIOS_DIR, load_yaml


class MolletUserAgentTests(unittest.TestCase):
    def test_manifest_user_agent_passes_cloudfront(self) -> None:
        raw = load_yaml(MUNICIPIOS_DIR / "mollet-del-valles" / "manifest.yaml")
        ua = raw["portal"]["config"]["user_agent"]
        self.assertTrue(ua.startswith("Mozilla/5.0"))
        self.assertIn("poc-bocm-mollet-del-valles", ua)

    def test_fetch_sends_mozilla_user_agent(self) -> None:
        adapter = MolletDelVallesAyuntamientoAdapter(
            "mollet-del-valles", {"request_delay_s": 0}
        )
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

        with mock.patch("municipio.adapters.mollet_del_valles.urllib.request.urlopen", urlopen):
            adapter._fetch("https://www.molletvalles.cat/ca/serveis/urbanisme")
        self.assertEqual(captured["ua"], DEFAULT_USER_AGENT)
        self.assertTrue(captured["ua"].startswith("Mozilla/5.0"))
