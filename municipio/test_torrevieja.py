import json
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from municipio.adapters.torrevieja import (
    BOARD_URL,
    EXPOSICION_URL,
    TorreviejaAyuntamientoAdapter,
)
from municipio.http import PortalReadError

BOARD_HTML = """
<table>
<tbody>
<tr>
<td class="class_name"><a href="https://torrevieja.sedelectronica.es/preview-document/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" title="Información pública del plan parcial">Anuncio</a></td>
<td class="class_folderCode">12/2026</td>
<td class="class_folderName">Planeamiento</td>
<td class="class_boardCategory">Urbanismo</td>
<td class="class_description">Información pública</td>
<td class="class_dateFrom">01/09/2026</td>
</tr>
</tbody>
</table>
"""
EXPOSICION_HTML = """
<html><body>
<h2>Modificación puntual del PGOU en el sector 12</h2>
<p>Información pública del expediente 1234/2026. Referencia catastral 1234567AB1234C.</p>
<a href="/es/node/99">Ver</a>
</body></html>
"""
SEED_HTML = """
<html><body>
<a href="/es/consulta-publica-previa/plan-parcial-sector-12">Consulta</a>
</body></html>
"""
ICV_ROW = {
    "titulo": "PLAN PARCIAL 12A AGUAS NUEVAS I",
    "fecha": "2010-01-01",
    "url": "https://visor.gva.es/visor/?capas=spaicv0702_inventario_su_suz",
    "tipo": "sector SU/SUZ",
    "wfs_id": "12",
    "cod_ine_mun": "03133",
    "pp": "PLAN PARCIAL 12A AGUAS NUEVAS I",
    "ue": None,
    "origen": "icv_wfs",
}


def _page(features: list[tuple[str, str]]) -> bytes:
    members = []
    for feature_id, ine in features:
        members.append(
            "<wfs:member><ms:InventarioSuSuz>"
            f"<ms:id>{feature_id}</ms:id><ms:cod_ine_mun>{ine}</ms:cod_ine_mun>"
            "</ms:InventarioSuSuz></wfs:member>"
        )
    return (
        '<wfs:FeatureCollection xmlns:wfs="http://www.opengis.net/wfs/2.0" '
        'xmlns:ms="http://mapserver.gis.umn.edu/mapserver">'
        + "".join(members)
        + "</wfs:FeatureCollection>"
    ).encode()


class TorreviejaSourceBoundaryTests(TestCase):
    def test_paginates_by_regional_count_and_publishes_only_exact_municipality(self) -> None:
        adapter = TorreviejaAyuntamientoAdapter("torrevieja")
        first = _page([(str(i), "03123") for i in range(200)])
        second = _page([("200", ""), ("201", "03123"), ("202", " 03133 ")])
        with patch.object(adapter, "_fetch_wfs", side_effect=[first, second]) as fetch:
            rows = adapter._collect_icv_wfs()

        self.assertEqual([(r["wfs_id"], r["cod_ine_mun"]) for r in rows], [("202", "03133")])
        self.assertEqual(adapter._icv_to_proyecto(rows[0])["cod_ine_mun"], "03133")
        urls = [call.args[0] for call in fetch.call_args_list]
        queries = [parse_qs(urlsplit(url).query) for url in urls]
        self.assertEqual([query["STARTINDEX"] for query in queries], [["0"], ["200"]])
        self.assertTrue(all(query["SORTBY"] == ["id"] for query in queries))

    def test_incomplete_collections_are_never_cached_as_success(self) -> None:
        adapter = TorreviejaAyuntamientoAdapter("torrevieja")
        with patch.object(adapter, "_fetch_wfs", return_value=b"<ExceptionReport/>"):
            with self.assertRaisesRegex(ValueError, "Expected a WFS FeatureCollection"):
                adapter._collect_icv_wfs()
        self.assertIsNone(adapter._wfs_cache)


class TorreviejaBoardTimeoutTests(TestCase):
    def _adapter(self) -> TorreviejaAyuntamientoAdapter:
        return TorreviejaAyuntamientoAdapter("torrevieja", {"request_delay_s": 0})

    def test_board_timeout_keeps_drupal_and_icv(self) -> None:
        adapter = self._adapter()

        def fake_fetch(url: str, retries: int | None = None) -> str:
            if "sedelectronica.es/board" in url:
                raise TimeoutError(
                    f"{BOARD_URL}: timeout after 2 attempts (45s per attempt): "
                    "<urlopen error timed out>"
                )
            if url == EXPOSICION_URL:
                return EXPOSICION_HTML
            if "torrevieja.es" in url:
                return SEED_HTML
            raise AssertionError(url)

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_fetch", side_effect=fake_fetch
        ), patch.object(adapter, "_collect_icv_wfs", return_value=[ICV_ROW]):
            out = Path(tmp) / "proyectos.jsonl"
            result = adapter.update_proyectos(out, Path(tmp) / "state.json")
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        self.assertEqual(result["status"], "ok")
        self.assertGreaterEqual(result["rows"], 3)
        origenes = {row["origen"] for row in rows}
        self.assertIn("icv_wfs", origenes)
        self.assertIn("exposicion_publica", origenes)
        self.assertIn("consulta_publica", origenes)
        self.assertNotIn("tablon", origenes)
        self.assertTrue(any("PGOU" in (row.get("titulo") or "") for row in rows))

    def test_board_portal_read_error_is_optional(self) -> None:
        adapter = self._adapter()
        with patch.object(
            adapter,
            "_fetch",
            side_effect=PortalReadError(f"{BOARD_URL}: IncompleteRead after 2 attempts"),
        ):
            self.assertEqual(adapter._collect_board(), [])

    def test_board_rows_still_collected_when_sede_responds(self) -> None:
        adapter = self._adapter()
        with patch.object(adapter, "_fetch", return_value=BOARD_HTML):
            rows = adapter._collect_board()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["expediente"], "12/2026")
        proyecto = adapter._board_to_proyecto(rows[0])
        self.assertIsNotNone(proyecto)
        self.assertEqual(proyecto["origen"], "tablon")

    def test_exposicion_timeout_does_not_abort_icv(self) -> None:
        adapter = self._adapter()

        def fake_fetch(url: str, retries: int | None = None) -> str:
            if url == EXPOSICION_URL:
                raise TimeoutError(f"{EXPOSICION_URL}: timeout after 2 attempts")
            if "sedelectronica.es/board" in url:
                return BOARD_HTML
            if "torrevieja.es" in url:
                return SEED_HTML
            raise AssertionError(url)

        with patch.object(adapter, "_fetch", side_effect=fake_fetch):
            exposicion = adapter._collect_exposicion_publica()
            board = adapter._collect_board()
        self.assertEqual(exposicion, [])
        self.assertEqual(len(board), 1)
