import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


def row(title, doc_id, date):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class GuadalupeBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = row("ACTA TRIBUNAL CONTRATACIÓN OFICIAL 2ª", "11111111-1111-1111-1111-111111111111", "02/12/2026")
        records = parse_rows(page, "https://guadalupe.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "ACTA TRIBUNAL CONTRATACIÓN OFICIAL 2ª")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(records[0]["url"], "https://guadalupe.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111")

    def test_reads_more_than_one_page_and_marks_complete(self):
        first = (
            '<table class="table"><tbody>' + row("BANDO DE ALCALDÍA", "11111111-1111-1111-1111-111111111111", "01/12/2026") +
            '</tbody></table><div id="pager" class="more_results"><a href="#" onclick="wicketAjaxGet(\'/more-1\')">Mostrar más</a></div>'
        )
        second = (
            '<ajax-response><component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
            '&lt;table&gt;&lt;tbody&gt;' + row("ACTA TRIBUNAL CONTRATACIÓN", "22222222-2222-2222-2222-222222222222", "02/12/2026").replace("<", "&lt;").replace(">", "&gt;") +
            '&lt;/tbody&gt;&lt;/table&gt;</component></ajax-response>'
        )
        calls = []

        def fetch(request: Request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://guadalupe.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
