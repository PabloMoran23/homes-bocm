from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://masdelasmatas.sedelectronica.es/board/"


def row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name"><a href="'
        f"https://masdelasmatas.sedelectronica.es/preview-document/{doc_id}"
        f'">{title}</a></td></tr>'
    )


class MasDeLasMatasBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        doc_id = "016b1c6d-8111-4dd7-9134-39448a78d766"
        records = parse_rows(row(doc_id, "Anuncio de convocatoria de empleo público"), BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Anuncio de convocatoria de empleo público")
        self.assertEqual(records[0]["documento_id"], doc_id)
        self.assertEqual(records[0]["url"], f"https://masdelasmatas.sedelectronica.es/preview-document/{doc_id}")
        self.assertTrue(records[0]["id"].startswith("gestiona-"))

    def test_reads_all_pages_and_deduplicates(self):
        first_id = "016b1c6d-8111-4dd7-9134-39448a78d766"
        second_id = "4fbb230b-fa2f-4ee4-9e5c-9c01ae20f886"
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + row(first_id, "Aviso municipal")
            + '</table><div class="more_results"><button onclick="wicketAjaxGet(\'?x=next\')">Más publicaciones</button></div>'
        )
        second = '<table class="AdvertisementBoardListPanel">' + row(second_id, "Reglamento municipal") + "</table>"
        seen_requests = []

        def fetch(request):
            seen_requests.append(request.full_url)
            return first if len(seen_requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(seen_requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["documento_id"] for notice in result.anuncios}, {first_id, second_id})


if __name__ == "__main__":
    unittest.main()
