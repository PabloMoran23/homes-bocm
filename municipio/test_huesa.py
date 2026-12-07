"""Deterministic tests for Huesa notice and planning capture."""
import unittest
from unittest.mock import patch

from municipio.adapters.huesa import HuesaAyuntamientoAdapter, parse_plan_publication
from municipio.gestiona_board import BoardResult, read_board

BOARD = "https://huesa.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://huesa.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">09/03/2026</td>
    </tr>'''


class HuesaNoticeTests(unittest.TestCase):
    def test_notice_from_non_urbanism_category_is_kept(self):
        page = _row("12345678-1234-1234-1234-123456789012", "Convocatoria de empleo público", "Empleo")
        result = read_board(BOARD, fetch=lambda request: page, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-03-09")
        self.assertIn("preview-document/12345678", result.anuncios[0]["url"])

    def test_reader_follows_show_more_and_keeps_all_categories(self):
        doc1 = "12345678-1234-1234-1234-123456789012"
        doc2 = "22345678-1234-1234-1234-123456789012"
        first = (
            _row(doc1, "Aprobación de presupuesto", "Hacienda")
            + '<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'next-page\')">Mostrar más</button></div>'
        )
        second = (
            '<ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
            + '<component id="rows"><![CDATA[' + _row(doc2, "Contrato de obras", "Contratación") + ']]></component></ajax-response>'
        )
        pages = iter((first, second))
        result = read_board(BOARD, fetch=lambda request: next(pages), sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Hacienda", "Contratación"})

    def test_adapter_uses_shared_board_result(self):
        expected = BoardResult(BOARD, [{"id": "stable", "titulo": "Bando"}], 2, False)
        adapter = HuesaAyuntamientoAdapter("huesa", {}, "https://huesa.sedelectronica.es")
        with patch("municipio.adapters.huesa.read_board", return_value=expected) as reader:
            self.assertIs(adapter.read_anuncios(BOARD), expected)
            reader.assert_called_once_with(BOARD)

    def test_plan_record_uses_explicit_publication_date(self):
        html = '''<article><h1>Publicación del Plan General de Urbanización de Huesa</h1>
        <p>Publicación del Plan General de Urbanización Municipal de Huesa en la Sede electrónica.
        fecha de publicación del 09/03/2026.</p></article>'''
        row = parse_plan_publication(html)[0]
        self.assertEqual(row["fecha_publicacion"], "2026-03-09")
        self.assertIsNone(row["fecha"])
        self.assertEqual(row["id"], parse_plan_publication(html)[0]["id"])


if __name__ == "__main__":
    unittest.main()
