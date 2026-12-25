"""La Puebla de Cazalla conserva Joomla y transparencia si el tablón agota el timeout."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.la_puebla_de_cazalla import (
    BOARD_URL,
    PGOU_INDEX_URL,
    TRANSP_URBANISMO_URL,
    LaPueblaDeCazallaAyuntamientoAdapter,
)
from municipio.http import PortalReadError

JOOMLA_HTML = (
    '<a href="/ayto/files/DefinitivaPgou.pdf">'
    "3. Aprobación definitiva PGOU. ANUNCIOS BOJA 12 Y 13 DE ENERO 2020</a>"
)
TRANSP_HTML = (
    '<a href="/export/sites/lapuebladecazalla/es/transparencia/'
    'Normas_Subsidiarias.pdf">Normas Subsidiarias</a>'
)
BOARD_HTML = """
<table>
<tr>
<td class="class_name"><a href="/preview-document/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" title="Aprobación inicial UR-3">Anuncio</a></td>
<td class="class_folderCode">1584/2023</td>
<td class="class_folderName">Actuaciones Urbanísticas</td>
<td class="class_boardCategory">Urbanismo</td>
<td class="class_description">Información pública UR-3</td>
<td class="class_dateFrom">01/09/2026</td>
</tr>
</table>
"""


class LaPueblaDeCazallaAdapterTests(unittest.TestCase):
    def _adapter(self) -> LaPueblaDeCazallaAyuntamientoAdapter:
        return LaPueblaDeCazallaAyuntamientoAdapter(
            "la-puebla-de-cazalla",
            {"request_delay_s": 0, "insecure_ssl": True},
        )

    def test_board_timeout_keeps_joomla_and_transparencia(self):
        adapter = self._adapter()

        def fake_fetch(url: str) -> str:
            if url == BOARD_URL:
                raise TimeoutError(
                    f"{BOARD_URL}: timeout after 3 attempts (90s per attempt): "
                    "<urlopen error timed out>"
                )
            if url == TRANSP_URBANISMO_URL:
                return TRANSP_HTML
            if url.startswith("http://www.pueblacazalla.org/ayto"):
                return JOOMLA_HTML if url == PGOU_INDEX_URL else ""
            raise AssertionError(url)

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_fetch", side_effect=fake_fetch
        ):
            out = Path(tmp) / "proyectos.jsonl"
            result = adapter.update_proyectos(out, Path(tmp) / "state.json")
            rows = [line for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 3)
        self.assertFalse(any('"origen": "tablon"' in line for line in rows))
        self.assertTrue(any('"origen": "joomla_pdf"' in line for line in rows))
        self.assertTrue(any('"origen": "transparencia"' in line for line in rows))
        self.assertTrue(any("DefinitivaPgou.pdf" in line for line in rows))
        self.assertTrue(any("Normas_Subsidiarias.pdf" in line for line in rows))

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
        self.assertEqual(rows[0]["expediente"], "1584/2023")
        proyecto = adapter._board_to_proyecto(rows[0])
        self.assertIsNotNone(proyecto)
        self.assertEqual(proyecto["origen"], "tablon")


if __name__ == "__main__":
    unittest.main()
