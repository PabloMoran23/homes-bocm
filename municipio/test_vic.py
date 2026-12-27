"""Vic conserva el RPUC si Plone o el tablón no responden."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from municipio.adapters.vic import VicAyuntamientoAdapter
from municipio.http import PortalReadError

BOARD = "https://seuelectronica.vic.cat/board"
RPUC_ROW = {
    "titulo": "Pla d'ordenació urbanística municipal",
    "tipo": "POUM",
    "expediente": "2018 / 067890 / C",
    "url": "https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/12345",
    "origen": "registro_rpuc",
    "rpuc_id": "12345",
    "key": "rpuc:12345",
}


class VicAdapterTests(unittest.TestCase):
    def test_board_timeout_keeps_rpuc_rows(self):
        adapter = self._adapter()
        board_timeout = TimeoutError(
            f"{BOARD}: timeout after 3 attempts (90s per attempt): <urlopen error timed out>"
        )

        def fake_plain(url, *, timeout=90):
            raise HTTPError(url, 403, "Forbidden", hdrs=None, fp=None)

        def fake_fetch(url, *, timeout=90):
            raise board_timeout

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "proyectos.jsonl"
            state = Path(tmp) / "state.json"
            with (
                patch.object(adapter, "_fetch_plain", side_effect=fake_plain),
                patch.object(adapter, "_fetch", side_effect=fake_fetch),
                patch.object(adapter, "_collect_rpuc_inventory", return_value=[RPUC_ROW]),
            ):
                result = adapter.update_proyectos(out, state)
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]

        self.assertEqual(result["status"], "partial")
        self.assertGreaterEqual(result["rows"], 1)
        self.assertTrue(any(row.get("origen") == "registro_rpuc" for row in rows))
        self.assertTrue(any("Pla d'ordenació" in str(row.get("titulo")) for row in rows))

    def test_board_portal_read_error_is_optional(self):
        adapter = self._adapter()
        with patch.object(
            adapter,
            "_fetch",
            side_effect=PortalReadError(f"{BOARD}: IncompleteRead after 3 attempts"),
        ):
            self.assertEqual(adapter._collect_board(), [])

    def test_plone_timeout_falls_back_to_rpuc(self):
        adapter = self._adapter()

        def fake_plain(url, *, timeout=90):
            raise TimeoutError(f"{url}: timeout after 3 attempts (90s per attempt)")

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "proyectos.jsonl"
            state = Path(tmp) / "state.json"
            with (
                patch.object(adapter, "_fetch_plain", side_effect=fake_plain),
                patch.object(adapter, "_collect_board", return_value=[]),
                patch.object(adapter, "_collect_rpuc_inventory", return_value=[RPUC_ROW]),
            ):
                result = adapter.update_proyectos(out, state)
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]

        self.assertEqual(result["status"], "partial")
        self.assertGreaterEqual(result["rows"], 1)
        self.assertTrue(any(row.get("origen") == "registro_rpuc" for row in rows))

    @staticmethod
    def _adapter() -> VicAyuntamientoAdapter:
        return VicAyuntamientoAdapter("vic", {"request_delay_s": 0})


if __name__ == "__main__":
    unittest.main()
