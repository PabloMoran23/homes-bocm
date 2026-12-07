"""Deterministic tests for Cervera del Río Alhama notice capture config."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


BOARD = "https://cerveradelrioalhama.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str = "Bandos") -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">{doc_id[:8]}</td>
    <td class="class_folderName">Juzgado de Paz</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Convocatoria pública</td>
    <td class="class_dateFrom">19/11/2026</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


def _page(row: str, more: bool = False) -> str:
    extra = """<div id="pager"><a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a></div>""" if more else ""
    return '<table id="AdvertisementBoardListPanel">' + row + '</table>' + extra


class CerveraNoticeTests(unittest.TestCase):
    def test_non_urban_notice_is_retained_with_explicit_date_and_metadata(self):
        doc_id = "12345678-1234-1234-1234-123456789abc"
        page = _page(_row(doc_id, "Convocatoria de Juez de Paz", "Bandos"))
        result = read_board(BOARD, fetch=lambda request: page, sleep=lambda _: None)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de Juez de Paz")
        self.assertEqual(notice["categoria"], "Bandos")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-19")
        self.assertTrue(notice["url"].startswith("https://cerveradelrioalhama.sedelectronica.es/"))

    def test_all_rows_across_ajax_pages_are_returned(self):
        ids = ["12345678-1234-1234-1234-123456789abc", "abcdefab-1234-1234-1234-123456789abc"]
        first = _page(_row(ids[0], "Convocatoria de Juez de Paz"), more=True)
        second = _page(_row(ids[1], "Aprobación de presupuesto", "Presupuesto"))

        def fetch(request):
            return first if request.full_url == BOARD else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Convocatoria de Juez de Paz", "Aprobación de presupuesto"])


if __name__ == "__main__":
    unittest.main()
