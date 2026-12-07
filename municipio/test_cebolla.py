"""Deterministic contract tests for the Cebolla municipal adapter."""
import unittest

from municipio.gestiona_board import parse_rows, read_board


def row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name">{title}<a href="/preview-document/{doc_id}">ver</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_boardCategory">Anuncios</td></tr>'''


class CebollaBoardTests(unittest.TestCase):
    URL = "https://ayuntamientodecebolla.sedelectronica.es/board/"

    def test_parser_keeps_non_urbanism_notice(self):
        doc_id = "12345678-1234-1234-1234-123456789012"
        records = parse_rows(row(doc_id, "Corte de suministro eléctrico"), self.URL)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Corte de suministro eléctrico ver")
        self.assertEqual(records[0]["expediente"], "EXP-1")
        self.assertTrue(records[0]["id"].startswith("gestiona-"))

    def test_reader_follows_multiple_pages_and_deduplicates(self):
        first_id = "12345678-1234-1234-1234-123456789012"
        second_id = "22345678-1234-1234-1234-123456789012"
        page1 = ('<table id="AdvertisementBoardListPanel">' + row(first_id, "Bando") +
                 '</table><a class="more_results" href="/next" '
                 "onclick=\"wicketAjaxGet('/next', null, null, null, null);return false;\">Más</a>")
        page2 = '<table id="AdvertisementBoardListPanel">' + row(second_id, "Ayuda social") + '</table>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return page1 if len(calls) == 1 else page2

        result = read_board(self.URL, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
