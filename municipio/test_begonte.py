import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://begonte.sedelectronica.es/board/"


def row(doc_id, title, category="", published=""):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">' + published + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">documento</a></td></tr>'
    )


class BegonteBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        document = "6b294340-e3dc-4600-9873-0e29df3f4d32"
        records = parse_rows(
            row(document, "Aviso de corte de auga", "Avisos", "03/12/2026"), BOARD
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Aviso de corte de auga")
        self.assertEqual(records[0]["categoria"], "Avisos")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(records[0]["documento_id"], document)

    def test_reader_follows_show_more_and_deduplicates(self):
        first = (
            '<table id="table"><tbody>' + row("00000000-0000-0000-0000-000000000001", "Bando")
            + '</tbody></table><a class="more_results" id="more" '
              'href="#" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>'
        )
        second = (
            '<ajax-response><component id="table"><![CDATA['
            '<table><tbody>'
            + row("00000000-0000-0000-0000-000000000001", "Bando")
            + row("00000000-0000-0000-0000-000000000002", "Ordenanza")
            + '</tbody></table>'
            ']]></component><component id="more"><![CDATA['
            '<div id="more" style="display:none"></div>'
            ']]></component></ajax-response>'
        )
        calls = []

        def fetch(request: Request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(calls, [BOARD, "https://begonte.sedelectronica.es/next"])


if __name__ == "__main__":
    unittest.main()
