from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.o_carballino import OCarballinoAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">123/2026</td>
      <td class="class_folderName">Procedemento Xenérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicación municipal</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class OCarballinoAdapterTests(unittest.TestCase):
    def test_adapter_uses_shared_gestiona_reader(self):
        expected = BoardResult("https://carballino.sedelectronica.gal/board/", [], 0, False)
        with patch("municipio.adapters.o_carballino.read_board", return_value=expected) as reader:
            result = OCarballinoAyuntamientoAdapter("o-carballino").read_anuncios(
                "https://carballino.sedelectronica.gal/board/"
            )
        self.assertIs(result, expected)
        reader.assert_called_once()

    def test_shared_reader_keeps_non_urbanism_notice_and_paginates(self):
        first = f'''<table class="AdvertisementBoardListPanel">
          {_row("11111111-1111-4111-8111-111111111111", "Convocatoria de emprego", "Emprego Público", "04/12/2026")}
        </table>
        <div class="more_results" id="pager"><button onclick="wicketAjaxGet('?pageToken=next')">Máis</button></div>'''
        second = (
            '<ajax-response>'
            '<component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
            '<component id="rows"><![CDATA['
            + _row("22222222-2222-4222-8222-222222222222", "Aprobación normativa", "Anuncios", "03/12/2026")
            + "]]></component></ajax-response>"
        )
        responses = iter((first, second))
        result = read_board(
            "https://carballino.sedelectronica.gal/board/",
            delay_s=0,
            fetch=lambda request: next(responses),
            sleep=lambda _: None,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if row["titulo"] == "Convocatoria de emprego")
        self.assertEqual(employment["categoria"], "Emprego Público")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-04")
        self.assertTrue(employment["url"].startswith("https://carballino.sedelectronica.gal/"))

    def test_planning_register_parser_preserves_official_metadata(self):
        html = '''<table class="table--ordenacion-territorio"><tbody><tr>
          <td>Plan Especial</td><td>Instrumentos</td><td>PERI AR-15 DO PXOM DO CONCELLO DO CARBALLIÑO</td>
          <td>07/10/2026</td><td>ROTPG/P/79/2026</td><td>Ourense</td><td>Municipal</td>
          <td>18/12/2025</td><td>09/02/2026</td><td>---</td><td></td>
          <td><a href="https://documents.example/plan.zip">Descargar</a></td>
        </tr></tbody></table>'''
        row = OCarballinoAyuntamientoAdapter.parse_planning(html)[0]
        self.assertEqual(row["expediente"], "ROTPG/P/79/2026")
        self.assertEqual(row["fecha_aprob"], "2025-12-18")
        self.assertEqual(row["fecha_publicacion"], "2026-02-09")
        self.assertEqual(row["url_documento"], "https://documents.example/plan.zip")


if __name__ == "__main__":
    unittest.main()
