"""Deterministic checks for the El Fondó de les Neus notice-board setup."""

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://fondoneus.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">Anuncios</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class ElFondoNoticeBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = row(
            "11111111-1111-1111-1111-111111111111",
            "BOLSA DE TRABAJO OPERARIO",
            "Empleo Público",
            "27/11/2026",
        )
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Empleo Público")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-11-27")
        self.assertEqual(
            records[0]["url"],
            "https://fondoneus.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111",
        )

    def test_reads_all_pages_and_deduplicates(self):
        first_id = "11111111-1111-1111-1111-111111111111"
        second_id = "22222222-2222-2222-2222-222222222222"
        pages = [
            row(first_id, "Aviso municipal", "Anuncios", "01/12/2026")
            + '<a class="more_results" href="/next" onclick="wicketAjaxGet(\'/next\')">Más</a>',
            '<ajax-response><component id="items"><![CDATA['
            + row(second_id, "Bolsa de empleo", "Empleo Público", "02/12/2026")
            + ']]></component></ajax-response>',
        ]
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return pages.pop(0)

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({record["documento_id"] for record in result.anuncios}, {first_id, second_id})


if __name__ == "__main__":
    unittest.main()
