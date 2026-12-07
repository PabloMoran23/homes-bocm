import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://puigpunyent.sedelectronica.es/board/"


def row(doc_id, title, *, category="", published=""):
    cells = f'<td class="class_name">{title}</td><td class="class_folderCode">EXP-1</td>'
    cells += f'<td class="class_folderName">Procedimiento</td><td class="class_boardCategory">{category}</td>'
    cells += f'<td class="class_dateFrom">{published}</td>'
    return f'<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>{cells}</tr>'


class PuigpunyentBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        html = row("11111111-1111-1111-1111-111111111111", "Convocatòria de feina", category="Recursos humans", published="04/08/2026")
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatòria de feina")
        self.assertEqual(records[0]["categoria"], "Recursos humans")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-08-04")
        self.assertTrue(records[0]["url"].startswith("https://puigpunyent.sedelectronica.es/preview-document/"))

    def test_reader_follows_ajax_pagination_to_confirmed_end(self):
        first = '<table>' + row("11111111-1111-1111-1111-111111111111", "Convocatòria") + '</table>'
        first += '<div class="more_results" id="id26"><button onclick="wicketAjaxGet(\'../?page=2\')">Més publicacions</button></div>'
        second = '<ajax-response><component id="table"><![CDATA[' + '<table>' + row("22222222-2222-2222-2222-222222222222", "Ordenança") + '</table>' + ']]></component>'
        second += '<component id="id26"><![CDATA[<div id="id26" style="display:none"></div>]]></component></ajax-response>'
        responses = iter((first, second))
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requests[1].get_header("Wicket-ajax"), "true")


if __name__ == "__main__":
    unittest.main()
