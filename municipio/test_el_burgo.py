from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://elburgo.sedelectronica.es/board/"


def _row(document_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/'
        f'{document_id}">{title}</a></td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">06/12/2026</td></tr>'
    )


def _more(token: str) -> str:
    return f'<a class="more_results" onclick="wicketAjaxGet(\'../?x={token}\',null)">Mostrar más</a>'


class ElBurgoAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_metadata(self):
        rows = parse_rows(_row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo"), BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["url"], "https://elburgo.sedelectronica.es/preview-document/00000000-0000-0000-0000-000000000001")

    def test_reader_follows_multiple_pages_and_deduplicates(self):
        pages = [
            _row("00000000-0000-0000-0000-000000000001", "Anuncio inicial") + _more("second"),
            "<ajax-response>"
            + _row("00000000-0000-0000-0000-000000000002", "Anuncio segunda página")
            + "</ajax-response>",
        ]
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return pages.pop(0)

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Anuncio inicial", "Anuncio segunda página"])


if __name__ == "__main__":
    unittest.main()
