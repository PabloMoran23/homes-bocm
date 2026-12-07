from __future__ import annotations

import unittest
from urllib.parse import urlparse

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://villalpando.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class VillalpandoBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo público", "06/12/2026")
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(urlparse(records[0]["url"]).scheme, "https")

    def test_reader_follows_all_exposed_pages(self):
        doc1 = "11111111-1111-4111-8111-111111111111"
        doc2 = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table><tbody>' + row(doc1, "Aviso municipal", "01/12/2026") + '</tbody></table>'
            '<a class="more_results" id="more1" href="#" '
            'onclick="wicketAjaxGet(\'/board/page2\')">Mostrar más</a>'
        )
        second = '<table><tbody>' + row(doc2, "Convocatoria de empleo público", "02/12/2026") + '</tbody></table>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({a["titulo"] for a in result.anuncios}, {"Aviso municipal", "Convocatoria de empleo público"})


if __name__ == "__main__":
    unittest.main()
