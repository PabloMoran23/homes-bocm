import unittest
from unittest.mock import patch

from municipio.adapters.mondonedo import MondonedoAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://mondonedo.sedelectronica.gal/board/"


def _row(doc_id: str, title: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://mondonedo.sedelectronica.gal/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedemento Xenérico</td>
      <td class="class_boardCategory">Anuncios</td><td class="class_description">Aviso municipal</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def _page(row: str, next_url: str | None = None) -> str:
    more = (
        f'<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'{next_url}\')">Mostrar más</button></div>'
        if next_url else ""
    )
    return f'<table class="AdvertisementBoardListPanel">{row}</table>{more}'


class MondonedoAdapterTests(unittest.TestCase):
    def test_planning_record_uses_verified_dates_and_stable_id(self):
        first = MondonedoAyuntamientoAdapter.planning_record()
        second = MondonedoAyuntamientoAdapter.planning_record()
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(first["fecha_aprob"], "2016-06-13")
        self.assertEqual(first["fecha_publicacion"], "2016-10-06")
        self.assertIsNone(first["lat"])
        self.assertTrue(first["url"].startswith("https://"))

    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        html = _page(_row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "04/11/2026"))
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-04")
        self.assertEqual(rows[0]["procedimiento"], "Procedemento Xenérico")
        self.assertTrue(rows[0]["url"].startswith("https://mondonedo.sedelectronica.gal/preview-document/"))

    def test_shared_reader_walks_all_pages_and_deduplicates(self):
        doc1 = "00000000-0000-0000-0000-000000000001"
        doc2 = "00000000-0000-0000-0000-000000000002"
        pages = [
            _page(_row(doc1, "Edicto finca", "01/11/2026"), "../?x=page-two"),
            '<ajax-response><component id="table"><![CDATA[' + _page(
                _row(doc1, "Edicto finca", "01/11/2026") + _row(doc2, "Anuncio bolsa de emprego", "02/11/2026")
            ) + " ]]></component></ajax-response>",
        ]
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return pages.pop(0)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(len(calls), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Edicto finca", "Anuncio bolsa de emprego"})

    def test_live_notice_parser_carries_category_and_dates(self):
        row = _row("00000000-0000-0000-0000-000000000003", "Publicación BOP presupuesto", "17/11/2026")
        parsed = parse_rows(_page(row), BOARD)[0]
        self.assertEqual(parsed["categoria"], "Anuncios")
        self.assertEqual(parsed["fecha_publicacion"], "2026-11-17")
        self.assertEqual(parsed["expediente"], "EXP-1")


if __name__ == "__main__":
    unittest.main()
