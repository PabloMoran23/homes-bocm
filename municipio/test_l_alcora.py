"""L'Alcora conserva WordPress e ICV si el tablón agota el timeout."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.l_alcora import (
    BOARD_URL,
    URBANISMO_URL,
    LAlcoraAyuntamientoAdapter,
)
from municipio.http import PortalReadError

SITEMAP_XML = """<?xml version="1.0"?>
<urlset>
<loc>https://lalcora.es/modificacion-pgou-sector-agricola/</loc>
</urlset>
"""
POST_HTML = """
<html>
<head><title>Modificación PGOU sector agrícola - Ajuntament de l'Alcora</title></head>
<body>
<time datetime="2024-05-10">10/05/2024</time>
</body>
</html>
"""
URBANISMO_HTML = """
<html><body>
<a href="https://lalcora.es/pgou-planejament/">PGOU</a>
</body></html>
"""
BOARD_HTML = """
<table>
<tbody>
<tr>
<td class="class_name"><a href="https://lalcora.sedelectronica.es/preview-document/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" title="Información pública del plan parcial">Anuncio</a></td>
<td class="class_folderCode">12/2026</td>
<td class="class_folderName">Planeamiento</td>
<td class="class_boardCategory">Urbanisme</td>
<td class="class_description">Información pública</td>
<td class="class_dateFrom">01/09/2026</td>
</tr>
</tbody>
</table>
"""
WFS_GML = b"""<?xml version="1.0"?>
<wfs:FeatureCollection xmlns:wfs="http://www.opengis.net/wfs/2.0" xmlns:gml="http://www.opengis.net/gml/3.2">
<wfs:member>
<InventarioSuSuz>
<cod_ine_mun>12011</cod_ine_mun>
<pp>AGRICOLA 1</pp>
<clasificacion>SUZ</clasificacion>
<id>1</id>
<msGeometry>
<gml:posList>40.06 -0.21 40.07 -0.21 40.07 -0.20 40.06 -0.21</gml:posList>
</msGeometry>
</InventarioSuSuz>
</wfs:member>
</wfs:FeatureCollection>
"""


class LAlcoraAdapterTests(unittest.TestCase):
    def _adapter(self) -> LAlcoraAyuntamientoAdapter:
        return LAlcoraAyuntamientoAdapter("l-alcora", {"request_delay_s": 0})

    def _timeout(self, url: str) -> TimeoutError:
        return TimeoutError(
            f"{url}: timeout after 3 attempts (60s per attempt): <urlopen error timed out>"
        )

    def test_board_timeout_keeps_wp_and_icv(self):
        adapter = self._adapter()

        def fake_fetch(url: str, *, timeout: int = 60) -> str:
            if "sedelectronica.es/board" in url:
                raise self._timeout(BOARD_URL)
            if "post-sitemap" in url:
                return SITEMAP_XML
            if "modificacion-pgou-sector-agricola" in url:
                return POST_HTML
            if url == URBANISMO_URL:
                return URBANISMO_HTML
            raise AssertionError(url)

        def fake_bytes(url: str, *, timeout: int = 90) -> bytes:
            if "terramapas.icv.gva.es" in url:
                return WFS_GML
            raise AssertionError(url)

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_fetch", side_effect=fake_fetch
        ), patch.object(adapter, "_fetch_bytes", side_effect=fake_bytes):
            out = Path(tmp) / "proyectos.jsonl"
            result = adapter.update_proyectos(out, Path(tmp) / "state.json")
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 2)
        origenes = {row["origen"] for row in rows}
        self.assertIn("icv_wfs", origenes)
        self.assertIn("wp_noticia", origenes)
        self.assertNotIn("tablon", origenes)
        self.assertTrue(any("AGRICOLA 1" in (row.get("titulo") or "") for row in rows))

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
        with patch.object(adapter, "_fetch", return_value=BOARD_HTML), patch.object(
            adapter, "_collect_wfs_proyectos", return_value=[]
        ):
            rows = adapter._collect_board()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["expediente"], "12/2026")
            proyecto = adapter._board_to_proyecto(rows[0])
        self.assertIsNotNone(proyecto)
        self.assertEqual(proyecto["origen"], "tablon")

    def test_icv_timeout_does_not_abort_other_sources(self):
        adapter = self._adapter()

        def fake_fetch(url: str, *, timeout: int = 60) -> str:
            if url == URBANISMO_URL:
                return URBANISMO_HTML
            if "sedelectronica.es/board" in url:
                return BOARD_HTML
            if "post-sitemap" in url:
                return "<urlset></urlset>"
            raise AssertionError(url)

        with patch.object(adapter, "_fetch", side_effect=fake_fetch), patch.object(
            adapter,
            "_fetch_bytes",
            side_effect=TimeoutError("icv timeout after 3 attempts"),
        ):
            icv = adapter._collect_wfs_proyectos()
            seed = adapter._collect_urbanismo_seed()
            board = adapter._collect_board()
        self.assertEqual(icv, [])
        self.assertGreaterEqual(len(seed), 1)
        self.assertEqual(len(board), 1)

    def test_sede_timeout_keeps_licencia_seed_pages(self):
        adapter = self._adapter()
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter,
            "_fetch",
            side_effect=self._timeout(BOARD_URL),
        ):
            out = Path(tmp) / "licencias.jsonl"
            result = adapter.update_licencias(out, Path(tmp) / "state.json")
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["rows"], 2)
        self.assertTrue(all(row.get("origen") != "tablon" for row in rows))


if __name__ == "__main__":
    unittest.main()
