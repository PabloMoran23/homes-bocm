"""Deterministic coverage for the El Campillo Gestiona source contract."""
import unittest

from municipio.gestiona_board import read_board


BOARD = "https://elcampillo.sedelectronica.es/board/"


def row(title: str, doc_id: str, category: str, publication: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento original</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
<td class="class_dateFrom">{publication}</td><td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class ElCampilloBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_without_filtering(self):
        html = '<div id="AdvertisementBoardListPanel">' + row(
            "Convocatoria de empleo público", "11111111-1111-1111-1111-111111111111",
            "Empleo Público", "18/11/2026",
        ) + "</div>"
        result = read_board(BOARD, fetch=lambda request: html, sleep=lambda _: None)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-18")
        self.assertEqual(notice["url"], "https://elcampillo.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111")

    def test_reads_all_rows_across_wicket_pages(self):
        first = (
            '<div id="AdvertisementBoardListPanel">'
            + row("Anuncio de presupuesto", "11111111-1111-1111-1111-111111111111", "Presupuesto", "18/11/2026")
            + """</div><a id="pager" class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</a>"""
        )
        second = (
            '<ajax-response><component id="results"><![CDATA['
            + row("Convocatoria de empleo", "22222222-2222-2222-2222-222222222222", "Empleo Público", "19/11/2026")
            + ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        )
        responses = iter((first, second))
        result = read_board(BOARD, fetch=lambda request: next(responses), sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["categoria"] for notice in result.anuncios}, {"Presupuesto", "Empleo Público"})
        self.assertEqual(len({notice["id"] for notice in result.anuncios}), 2)


if __name__ == "__main__":
    unittest.main()
