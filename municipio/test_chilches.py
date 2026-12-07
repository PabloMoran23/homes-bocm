import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://xilxes.sedelectronica.es/board/"


def row(doc_id, title, category):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento municipal</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class ChilchesBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_category_and_date(self):
        parsed = parse_rows(row("11111111-1111-1111-1111-111111111111", "Convocatoria de empleo", "Recursos Humanos"), BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["categoria"], "Recursos Humanos")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-02")
        self.assertTrue(parsed[0]["url"].startswith("https://"))

    def test_reads_second_page_and_confirms_end(self):
        first = row("11111111-1111-1111-1111-111111111111", "Convocatoria", "Empleo") + (
            '<a id="pager" class="more_results" href="#" '
            'onclick="wicketAjaxGet(\'/next-page\')">Más publicaciones</a>'
        )
        last = (
            '<ajax-response><component id="pager">'
            '&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
            '</component><component id="rows">'
            + (row("22222222-2222-2222-2222-222222222222", "Aprobación de presupuesto", "Presupuesto").replace("<", "&lt;").replace(">", "&gt;"))
            + '</component></ajax-response>'
        )
        seen = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else last

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(seen, [BOARD, "https://xilxes.sedelectronica.es/next-page"])


if __name__ == "__main__":
    unittest.main()
