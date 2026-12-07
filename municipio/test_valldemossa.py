"""Deterministic contract tests for the Valldemossa Gestiona notice capture."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


BOARD = "https://valldemossa.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''<tr>
<td class="class_name"><a href="https://valldemossa.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">EXP-2026-{doc_id[:3]}</td>
<td class="class_folderName">{procedure}</td>
<td class="class_boardCategory">{category}</td>
<td class="class_description">Descripción de {title}</td>
<td class="class_dateFrom">{date}</td></tr>'''


def page(rows: str, more: bool) -> str:
    control = ('<a id="pager" class="more_results" '
               'onclick="wicketAjaxGet(\'../?page=next\')">Más</a>') if more else ""
    return '<table class="AdvertisementBoardListPanel">' + rows + control + '</table>'


class ValldemossaBoardTests(unittest.TestCase):
    def test_non_urbanism_employment_notice_keeps_original_metadata(self):
        html = page(row("11111111-1111-4111-8111-111111111111",
                        "Convocatòria de personal", "Anuncios",
                        "Seleccions de Personal", "22/06/2026"), False)
        result = read_board(BOARD, fetch=lambda request: html, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatòria de personal")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Seleccions de Personal")
        self.assertEqual(notice["fecha_publicacion"], "2026-06-22")
        self.assertTrue(notice["url"].startswith("https://"))
        self.assertFalse(result.truncated)

    def test_reader_visits_all_pages_and_deduplicates_rows(self):
        first = page(row("11111111-1111-4111-8111-111111111111", "Aviso", "Anuncios",
                         "General", "01/02/2026"), True)
        second = ('<ajax-response>' + row("22222222-2222-4222-8222-222222222222",
                                           "Anuncio no urbanístico", "Anuncios",
                                           "Cementerio", "03/02/2026") + '</ajax-response>')
        calls = []

        def fetch(request: urllib.request.Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({notice["titulo"] for notice in result.anuncios},
                         {"Aviso", "Anuncio no urbanístico"})
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
