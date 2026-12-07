import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://viveiro.sedelectronica.es/board/"


def row(doc_id, title):
    return f'''<tr><td class="class_name"><a href="https://viveiro.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td><td class="class_folderCode">EXP-1</td><td class="class_boardCategory">Aviso</td></tr>'''


class ViveiroBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = row("11111111-1111-1111-1111-111111111111", "Convocatoria de listas de emprego")
        parsed = parse_rows(html, BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Convocatoria de listas de emprego")
        self.assertEqual(parsed[0]["categoria"], "Aviso")
        self.assertEqual(parsed[0]["url"], "https://viveiro.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111")

    def test_reader_follows_multiple_pages(self):
        doc1, doc2 = "11111111-1111-1111-1111-111111111111", "22222222-2222-2222-2222-222222222222"
        first = '<table class="AdvertisementBoardListPanel">' + row(doc1, "Bando de festas") + '<div class="more_results" id="pager"><a onclick="wicketAjaxGet(\'/next\')">more</a></div>'
        second = ('<ajax-response><component id="pager"><![CDATA[<div id="pager" '
                  'style="display:none"></div>]]></component><component id="rows"><![CDATA['
                  + row(doc2, "Bases de emprego") + ']]></component></ajax-response>')
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
