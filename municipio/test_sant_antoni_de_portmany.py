"""Sant Antoni de Portmany conserva el PGOU si el tablón agota el timeout."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

from municipio.adapters.sant_antoni_de_portmany import (
    BOARD_URL,
    PGOU_AVANCE_URL,
    SantAntoniDePortmanyAyuntamientoAdapter,
)
from municipio.http import PortalReadError

PGOU_HTML = """
<html><body>
<table>
<tr>
<td>Memoria Avance castellano</td>
<td><a href="https://santantoni.sedelectronica.es/doc/3YX7Q5W3CD9CH3SFQ7J9J95NT">doc</a></td>
</tr>
</table>
</body></html>
"""
BOARD_HTML = """
<table>
<tbody>
<tr>
<td class="class_name"><a href="https://santantoni.sedelectronica.es/preview-document/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" title="Información pública del avance PGOU">Anuncio</a></td>
<td class="class_folderCode">915/2025</td>
<td class="class_folderName">Planeamiento</td>
<td class="class_boardCategory">Urbanisme</td>
<td class="class_description">Información pública</td>
<td class="class_dateFrom">01/09/2026</td>
</tr>
</tbody>
</table>
"""


class SantAntoniDePortmanyAdapterTests(unittest.TestCase):
    def _adapter(self) -> SantAntoniDePortmanyAyuntamientoAdapter:
        return SantAntoniDePortmanyAyuntamientoAdapter(
            "sant-antoni-de-portmany",
            {"request_delay_s": 0},
        )

    def test_board_timeout_keeps_pgou_rows(self):
        adapter = self._adapter()

        def fake_fetch(url: str, *, timeout: int = 60) -> str:
            if "sedelectronica.es/board" in url:
                raise TimeoutError(
                    f"{BOARD_URL}: timeout after 3 attempts (60s per attempt): "
                    "<urlopen error timed out>"
                )
            if url == PGOU_AVANCE_URL:
                return PGOU_HTML
            raise AssertionError(url)

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_fetch", side_effect=fake_fetch
        ):
            out = Path(tmp) / "proyectos.jsonl"
            result = adapter.update_proyectos(out, Path(tmp) / "state.json")
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 2)
        origenes = {row["origen"] for row in rows}
        self.assertIn("sede_doc_pgou", origenes)
        self.assertIn("web_pgou", origenes)
        self.assertNotIn("tablon", origenes)
        self.assertTrue(any("Memoria Avance" in (row.get("titulo") or "") for row in rows))

    def test_board_tls_cut_is_optional(self):
        adapter = self._adapter()
        with patch.object(
            adapter,
            "_fetch",
            side_effect=URLError("[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol"),
        ):
            self.assertEqual(adapter._collect_board(), [])

    def test_board_portal_read_error_is_optional(self):
        adapter = self._adapter()
        with patch.object(
            adapter,
            "_fetch",
            side_effect=PortalReadError(f"{BOARD_URL}: IncompleteRead after 3 attempts"),
        ):
            self.assertEqual(adapter._collect_board(), [])

    def test_board_rows_still_collected_when_sede_responds(self):
        adapter = self._adapter()
        with patch.object(adapter, "_fetch", return_value=BOARD_HTML):
            rows = adapter._collect_board()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["expediente"], "915/2025")
        proyecto = adapter._board_to_proyecto(rows[0])
        self.assertIsNotNone(proyecto)
        self.assertEqual(proyecto["origen"], "tablon")

    def test_pgou_timeout_does_not_abort_seeds(self):
        adapter = self._adapter()

        def fake_fetch(url: str, *, timeout: int = 60) -> str:
            if url == PGOU_AVANCE_URL:
                raise TimeoutError(f"{PGOU_AVANCE_URL}: timeout after 3 attempts")
            if "sedelectronica.es/board" in url:
                return BOARD_HTML
            raise AssertionError(url)

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_fetch", side_effect=fake_fetch
        ):
            out = Path(tmp) / "proyectos.jsonl"
            result = adapter.update_proyectos(out, Path(tmp) / "state.json")
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 1)
        origenes = {row["origen"] for row in rows}
        self.assertIn("web_pgou", origenes)
        self.assertIn("tablon", origenes)
        self.assertNotIn("sede_doc_pgou", origenes)

    def test_licencias_board_timeout_does_not_raise(self):
        adapter = self._adapter()
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter,
            "_fetch",
            side_effect=TimeoutError(f"{BOARD_URL}: timeout after 3 attempts"),
        ):
            out = Path(tmp) / "licencias.jsonl"
            result = adapter.update_licencias(out, Path(tmp) / "state.json")
        self.assertEqual(result["status"], "ok")


if __name__ == "__main__":
    unittest.main()
