from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from municipio.adapters.gata_de_gorgos import (
    BOARD_URL,
    GVA_BASE,
    TAULER_URL,
    GataDeGorgosAyuntamientoAdapter,
)
from municipio.http import PortalReadError

BOARD_HTML = """
<table>
<tbody>
<tr>
<td class="class_name"><a href="https://gatadegorgos.sedelectronica.es/preview-document/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" title="Información pública del plan parcial">Anuncio</a></td>
<td class="class_folderCode">12/2026</td>
<td class="class_folderName">Planeamiento</td>
<td class="class_boardCategory">Urbanismo</td>
<td class="class_description">Información pública</td>
<td class="class_dateFrom">01/09/2026</td>
</tr>
</tbody>
</table>
"""
GVA_HTML = """
<html><body>
<a href="PGOU.pdf">PGOU Gata de Gorgos</a>
</body></html>
"""
WP_HTML = """
<html><body>
<article>
<h2 class="entry-title"><a href="https://www.gatadegorgos.org/informacio-publica-plans/">Información pública del sector PLANS</a></h2>
<time datetime="2026-09-01"></time>
</article>
</body></html>
"""
ICV_ZONE = {
    "denominaci": "NORMAS SUBSIDIARIAS",
    "expediente": "00000000",
    "tipo": "normas subsidiarias",
    "geom_geojson": None,
    "geometry_source_url": "https://terramapas.icv.gva.es/0702_Planeamiento",
}


class GataDeGorgosBoardTimeoutTests(TestCase):
    def _adapter(self) -> GataDeGorgosAyuntamientoAdapter:
        return GataDeGorgosAyuntamientoAdapter("gata-de-gorgos", {"request_delay_s": 0})

    def test_board_timeout_keeps_gva_and_icv(self) -> None:
        adapter = self._adapter()

        def fake_fetch(url: str, **kwargs) -> str:
            if "sedelectronica.es/board" in url:
                raise TimeoutError(
                    f"{BOARD_URL}: timeout after 3 attempts (60s per attempt): "
                    "<urlopen error timed out>"
                )
            if "gatadegorgos.org" in url:
                return WP_HTML
            if "politicaterritorial.gva.es" in url:
                return GVA_HTML
            raise AssertionError(url)

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_fetch", side_effect=fake_fetch
        ), patch.object(adapter, "_collect_icv_zones", return_value=[ICV_ZONE]):
            out = Path(tmp) / "proyectos.jsonl"
            result = adapter.update_proyectos(out, Path(tmp) / "state.json")
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 3)
        origenes = {row["origen"] for row in rows}
        self.assertIn("icv_wfs", origenes)
        self.assertIn("gva_planeamiento", origenes)
        self.assertIn("wp_tauler", origenes)
        self.assertNotIn("tablon", origenes)
        self.assertTrue(any("NORMAS SUBSIDIARIAS" in (row.get("titulo") or "") for row in rows))

    def test_board_portal_read_error_is_optional(self) -> None:
        adapter = self._adapter()
        with patch.object(
            adapter,
            "_fetch",
            side_effect=PortalReadError(f"{BOARD_URL}: IncompleteRead after 3 attempts"),
        ):
            self.assertEqual(adapter._collect_board(), [])

    def test_board_rows_still_collected_when_sede_responds(self) -> None:
        adapter = self._adapter()
        with patch.object(adapter, "_fetch", return_value=BOARD_HTML), patch.object(
            adapter, "_collect_icv_zones", return_value=[]
        ):
            rows = adapter._collect_board()
            proyecto = adapter._board_to_proyecto(rows[0])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["expediente"], "12/2026")
        self.assertIsNotNone(proyecto)
        self.assertEqual(proyecto["origen"], "tablon")

    def test_wp_timeout_does_not_abort_gva(self) -> None:
        adapter = self._adapter()

        def fake_fetch(url: str, **kwargs) -> str:
            if "category/noticies/tauler-danuncis" in url:
                raise TimeoutError(f"{TAULER_URL}: timeout after 3 attempts")
            if "politicaterritorial.gva.es" in url:
                return GVA_HTML
            raise AssertionError(url)

        with patch.object(adapter, "_fetch", side_effect=fake_fetch):
            posts = adapter._collect_wp_posts()
            gva = adapter._collect_gva_entries(GVA_BASE)
        self.assertEqual(posts, [])
        self.assertEqual(len(gva), 1)
        self.assertIn("PGOU", gva[0]["titulo"])

    def test_licencias_keep_info_pages_when_board_times_out(self) -> None:
        adapter = self._adapter()

        def fake_fetch(url: str, **kwargs) -> str:
            if "sedelectronica.es/board" in url:
                raise TimeoutError(f"{BOARD_URL}: timeout after 3 attempts")
            if "gatadegorgos.org" in url:
                return WP_HTML
            raise AssertionError(url)

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_fetch", side_effect=fake_fetch
        ):
            out = Path(tmp) / "licencias.jsonl"
            result = adapter.update_licencias(out, Path(tmp) / "state.json")
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 4)
        self.assertTrue(all(row.get("origen") != "tablon" for row in rows))
