import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://quesada.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_boardCategory">' + category + "</td>"
        '<td class="class_dateFrom">05/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '"></a></tr>'
    )


class QuesadaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = row("11111111-1111-4111-8111-111111111111", "Convocatoria de pleno")
        from municipio.gestiona_board import parse_rows

        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de pleno")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-05")
        self.assertEqual(records[0]["url"], "https://quesada.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reads_multiple_pages_and_marks_click_cap(self):
        first = (
            '<table>' + row("11111111-1111-4111-8111-111111111111", "Pleno") + "</table>"
            '<div class="more_results" id="pager"><a wicketAjaxGet(\'/board/page2\')>Más</a></div>'
        )
        second = (
            '<table>' + row("22222222-2222-4222-8222-222222222222", "Subvención") + "</table>"
            '<div class="more_results" id="pager"><a wicketAjaxGet(\'/board/page3\')>Más</a></div>'
        )
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, max_clicks=1, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertTrue(result.truncated)
        self.assertEqual({r["titulo"] for r in result.anuncios}, {"Pleno", "Subvención"})


if __name__ == "__main__":
    unittest.main()
