"""Antequera conserva el tablón municipal y el PGOU si la sede agota el timeout."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.antequera import (
    BOARD_URL,
    PGOU_SEEDS,
    URBANISMO_TABLON,
    AntequeraAyuntamientoAdapter,
)
from municipio.http import PortalReadError

SOLR_HTML = """
<h3>
  <a href="/ayuntamiento/tablon-de-anuncios/Urbanismo/PROYECTO-DE-ACTUACION-EXP.-2022-PROYA000002./" title="PROYECTO DE ACTUACIÓN EXP. 2022-PROYA000002.">PROYECTO DE ACTUACIÓN EXP. 2022-PROYA000002.</a>
</h3>
<p>
  ADMISIÓN A TRAMITE DEL PROYECTO DE ACTUACIÓN PARA ACTIVIDAD COMERCIALIZACIÓN
  DE PRODUCTOS AGRICOLAS. EXP. 2022-PROYA000002.
</p>
<time datetime="2026-12-11T10:46:00.000+01:00">11/12/2026</time>
"""
PGOU_HTML = (
    '<a href="/export/sites/ayto-antequera/normativa/'
    'plan-general-de-ordenacion-urbanistica/Huertos-de-la-Moraleda/'
    'CONVENIO-URBANISTICO-FIRMADO.pdf">Convenio urbanístico</a>'
)
BOARD_HTML = """
<table>
<tr>
<td class="class_name"><a href="/preview-document/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" title="Aprobación inicial del plan parcial">Anuncio</a></td>
<td class="class_folderCode">12/2026</td>
<td class="class_folderName">Planeamiento</td>
<td class="class_boardCategory">Urbanismo</td>
<td class="class_description">Información pública</td>
<td class="class_dateFrom">01/09/2026</td>
</tr>
</table>
"""


class AntequeraAdapterTests(unittest.TestCase):
    def _adapter(self) -> AntequeraAyuntamientoAdapter:
        return AntequeraAyuntamientoAdapter(
            "antequera",
            {"request_delay_s": 0, "insecure_ssl": True},
        )

    def test_board_timeout_keeps_solr_pgou_and_situa(self):
        adapter = self._adapter()

        def fake_fetch(url: str, *, use_sede_ssl: bool = False) -> str:
            if "sedelectronica.es/board" in url:
                raise TimeoutError(
                    f"{BOARD_URL}: timeout after 3 attempts (90s per attempt): "
                    "<urlopen error timed out>"
                )
            if "tablon-de-anuncios/Urbanismo" in url:
                return SOLR_HTML if url.rstrip("/").endswith("Urbanismo") else ""
            if url in PGOU_SEEDS:
                return PGOU_HTML if url == PGOU_SEEDS[0] else ""
            raise AssertionError(url)

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_fetch", side_effect=fake_fetch
        ):
            out = Path(tmp) / "proyectos.jsonl"
            result = adapter.update_proyectos(out, Path(tmp) / "state.json")
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 3)
        origenes = {row["origen"] for row in rows}
        self.assertIn("situa", origenes)
        self.assertIn("tablon_urbanismo", origenes)
        self.assertIn("pgou_pdf", origenes)
        self.assertNotIn("tablon_sede", origenes)
        self.assertTrue(any("2022-PROYA000002" in (row.get("expte") or "") for row in rows))
        self.assertTrue(any("CONVENIO-URBANISTICO-FIRMADO.pdf" in row["url"] for row in rows))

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
        self.assertEqual(rows[0]["expediente"], "12/2026")
        proyecto = adapter._board_to_proyecto(rows[0])
        self.assertIsNotNone(proyecto)
        self.assertEqual(proyecto["origen"], "tablon_sede")

    def test_solr_timeout_does_not_abort_pgou(self):
        adapter = self._adapter()

        def fake_fetch(url: str, *, use_sede_ssl: bool = False) -> str:
            if "tablon-de-anuncios/Urbanismo" in url:
                raise TimeoutError(f"{URBANISMO_TABLON}: timeout after 3 attempts")
            if url in PGOU_SEEDS:
                return PGOU_HTML if url == PGOU_SEEDS[0] else ""
            if "sedelectronica.es/board" in url:
                return BOARD_HTML
            raise AssertionError(url)

        with patch.object(adapter, "_fetch", side_effect=fake_fetch):
            solr = adapter._collect_solr_tablon(
                adapter.urbanismo_tablon, "psolrlisturb", 8, urbanismo=True
            )
            pgou = adapter._collect_pgou_pdfs()
        self.assertEqual(solr, [])
        self.assertGreaterEqual(len(pgou), 1)
        self.assertTrue(any("CONVENIO-URBANISTICO-FIRMADO.pdf" in row["url"] for row in pgou))


if __name__ == "__main__":
    unittest.main()
