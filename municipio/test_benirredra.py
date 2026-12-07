"""Benirredrà's shared Gestiona board capture contract."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://benirredra.sedelectronica.es/board/"
DOC_1 = "11111111-1111-4111-8111-111111111111"
DOC_2 = "22222222-2222-4222-8222-222222222222"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">document</a></td></tr>'
    )


class BenirredraGestionaReaderTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_without_filtering(self) -> None:
        page = (
            '<table><tbody>'
            + _row(DOC_1, "Bases del proceso selectivo de auxiliar", "Ocupació pública", "03/12/2026")
            + '</tbody></table>'
        )
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Bases del proceso selectivo de auxiliar")
        self.assertEqual(notice["categoria"], "Ocupació pública")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertEqual(notice["url"], "https://benirredra.sedelectronica.es/preview-document/" + DOC_1)

    def test_follows_all_pages_and_deduplicates_rows(self) -> None:
        first = (
            '<table><tbody>' + _row(DOC_1, "Bando de información municipal", "Avisos", "01/12/2026")
            + '</tbody></table><a class="more_results" href="#" '
            "onclick=\"wicketAjaxGet('/next-page')\">Mostrar más</a>"
        )
        second = '<table><tbody>' + _row(DOC_2, "Bases de ayuda escolar", "Subvenciones", "02/12/2026") + '</tbody></table>'
        seen: list[str] = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, max_clicks=3, sleep=lambda _: None)
        self.assertEqual(len(seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["documento_id"] for row in result.anuncios], [DOC_1, DOC_2])
        self.assertEqual([row["fecha_publicacion"] for row in result.anuncios], ["2026-12-01", "2026-12-02"])


if __name__ == "__main__":
    unittest.main()
