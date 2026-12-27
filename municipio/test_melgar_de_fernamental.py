"""Melgar de Fernamental keeps PLAI/WFS rows when the sede hangs."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.melgar_de_fernamental import MelgarDeFernamentalAyuntamientoAdapter
from municipio.http import PortalReadError


BOARD_HTML = """
<table><tbody>
<tr>
<td>Licencia de obra mayor</td>
<td>LIC-2026/01</td>
<td>Licencia urbanística</td>
<td>Urbanismo</td>
<td>Solicitud de licencia</td>
<td>02/12/2026</td>
<td><a href="https://melgardefernamental.sedelectronica.es/preview-document/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" title="Licencia de obra mayor">Ver</a></td>
</tr>
</tbody></table>
"""


class MelgarDeFernamentalSedeTimeoutTest(unittest.TestCase):
    def setUp(self) -> None:
        self.adapter = MelgarDeFernamentalAyuntamientoAdapter("melgar-de-fernamental")
        self.adapter.delay_s = 0

    def test_hung_sede_is_fetched_once_and_plai_rows_remain(self) -> None:
        sede_calls: list[str] = []

        def fetch(url: str, *, sede: bool = False) -> str:
            if sede:
                sede_calls.append(url)
                raise TimeoutError(f"{url}: timeout after 2 attempts")
            raise AssertionError(f"unexpected non-sede fetch: {url}")

        plai = [{
            "titulo": "NORMAS URBANÍSTICAS MUNICIPALES",
            "fecha": "2010-01-01",
            "url": "https://servicios.jcyl.es/PlanPublica/openDocumento.do?cDocId=1",
            "instrumento": "NUM",
            "origen": "plai_jcyl",
        }]
        wfs = [{
            "titulo": "UN-2",
            "fecha": None,
            "tipo": "sector urbanístico",
            "url": "https://idecyl.jcyl.es/geoserver/urbanismo/ows",
            "origen": "idecyl_wfs",
            "wfs_layer": "urbanismo:plau_cyl_sectores",
            "wfs_key": "un-2",
        }]

        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "proyectos.jsonl"
            state = Path(directory) / "proyectos.state.json"
            with (
                patch.object(self.adapter, "_fetch", side_effect=fetch),
                patch.object(self.adapter, "_collect_plai", return_value=plai),
                patch.object(self.adapter, "_collect_wfs", return_value=wfs),
                patch.object(self.adapter, "_attach_geometry"),
            ):
                result = self.adapter.update_proyectos(out, state)
                titles = {row["titulo"] for row in self.adapter._load_jsonl(out)}
                licencias = self.adapter._collect_licencias()

        self.assertEqual(sede_calls, [self.adapter.board_url])
        self.assertGreaterEqual(result["rows"], 2)
        self.assertIn("NORMAS URBANÍSTICAS MUNICIPALES", titles)
        self.assertIn("UN-2", titles)
        self.assertTrue(
            any(
                "licencia" in str(row.get("titulo") or "").lower()
                or "obra" in str(row.get("titulo") or "").lower()
                for row in licencias
            )
        )

    def test_portal_read_error_does_not_drop_seed_tramites(self) -> None:
        def fetch(url: str, *, sede: bool = False) -> str:
            if sede:
                raise PortalReadError(f"{url}: EOFError after 2 attempts")
            raise AssertionError(url)

        with patch.object(self.adapter, "_fetch", side_effect=fetch):
            rows = self.adapter._collect_tramites()

        self.assertTrue(rows)
        self.assertTrue(all(row["origen"] == "pagina_informativa" for row in rows))

    def test_successful_board_is_reused_on_the_second_collect(self) -> None:
        calls: list[str] = []

        def fetch(url: str, *, sede: bool = False) -> str:
            calls.append(url)
            if url == self.adapter.board_url:
                return BOARD_HTML
            return "<html></html>"

        with patch.object(self.adapter, "_fetch", side_effect=fetch):
            first = self.adapter._collect_board()
            second = self.adapter._collect_board()

        self.assertEqual(len(first), 1)
        self.assertEqual(first[0]["expediente"], "LIC-2026/01")
        self.assertEqual(second, first)
        self.assertEqual(calls, [self.adapter.board_url, self.adapter.info_url])


if __name__ == "__main__":
    unittest.main()
