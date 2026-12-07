from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from municipio.adapters.viver import parse_projects
from municipio.gestiona_board import read_board
from municipio.manifest import load_manifest
from municipio.anuncios_runner import update


def _row(doc_id: str, title: str, expediente: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://viver.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">Selecciones de Personal y Provisiones de Puestos</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class ViverAdapterTests(unittest.TestCase):
    def test_project_record_uses_verified_official_instrument(self):
        html = f'<a href="{"https://viver.es/" + "archivos-grandes/PGOU-Viver/fichas/PGOU%20VIVER%202018%20-%20FICHAS%20DE%20PLANEAMIENTO%20Y%20GESTION_firmado.pdf"}">PGOU VIVER 2017 -FICHAS DE PLANEAMIENTO Y GESTIÓN</a>'
        record = parse_projects(html)[0]
        self.assertEqual("12140", record["codigo_ine"])
        self.assertEqual("2018-06-28", record["fecha_aprob"])
        self.assertIsNone(record["geometry"])

    def test_shared_reader_keeps_non_urbanism_notice_and_paginates(self):
        first = '<table><tbody>' + _row(
            "11111111-1111-4111-8111-111111111111",
            "Bolsa de empleo auxiliar administrativo", "220/2026", "Anuncios", "02/12/2026",
        ) + '</tbody></table><a id="pager" class="more_results" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        second_row = _row(
            "22222222-2222-4222-8222-222222222222",
            "Lista provisional bolsa auxiliar administrativo", "219/2026", "Anuncios", "01/12/2026",
        )
        last = '<ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component><component id="rows"><![CDATA[' + second_row + ']]></component></ajax-response>'
        seen = []

        def fetch(request):
            seen.append(request.full_url)
            return first if len(seen) == 1 else last

        result = read_board("https://viver.sedelectronica.es/board/", fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(2, len(result.anuncios))
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)
        self.assertIn("empleo", result.anuncios[0]["titulo"].lower())
        self.assertEqual("2026-12-02", result.anuncios[0]["fecha_publicacion"])

    def test_capture_writes_complete_notice_to_requested_evidence_dir(self):
        manifest = load_manifest("viver")
        html = "<table>" + _row(
            "11111111-1111-4111-8111-111111111111",
            "Bolsa de empleo auxiliar administrativo", "220/2026", "Anuncios", "02/12/2026",
        ) + "</table>"

        def read_fixture(url, **settings):
            return read_board(url, fetch=lambda request: html, sleep=lambda _: None, **settings)

        with TemporaryDirectory() as tmp:
            manifest._output_dir = Path(tmp)
            result = update(manifest, read=read_fixture)
            self.assertEqual("ok", result["status"], result)
            self.assertGreater(result["rows"], 0)
            self.assertFalse(result["truncated"])
            self.assertTrue((Path(tmp) / "anuncios.jsonl").is_file())
            self.assertTrue((Path(tmp) / "anuncios_state.json").is_file())


if __name__ == "__main__":
    unittest.main()
