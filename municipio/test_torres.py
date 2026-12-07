import unittest

from municipio.gestiona_board import parse_rows, read_board


def row(doc, title):
    return (f'<tr><td class="class_name">{title}</td>'
            f'<td class="class_folderCode">EXP-{doc}</td>'
            f'<td class="class_boardCategory">General</td>'
            f'<td><a href="/preview-document/{doc}">Ver</a></td></tr>')


class TorresBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        doc = "1a177168-553d-409c-a0e8-ef2dc252b635"
        records = parse_rows(row(doc, "Convocatoria de empleo público"),
                             "https://aytorres.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(records[0]["expediente"], "EXP-" + doc)
        self.assertTrue(records[0]["url"].startswith("https://aytorres.sedelectronica.es/preview-document/"))

    def test_reads_multiple_pages(self):
        url = "https://aytorres.sedelectronica.es/board/"
        first = ("<html>" + row("1a177168-553d-409c-a0e8-ef2dc252b635", "Aviso municipal")
                 + '<a class="more_results" href="/next" onclick="wicketAjaxGet(\'/next\')">Más</a></html>')
        second = "<ajax-response>" + row("2b177168-553d-409c-a0e8-ef2dc252b635", "Lista de admitidos") + "</ajax-response>"
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(url, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Aviso municipal", "Lista de admitidos"])


if __name__ == "__main__":
    unittest.main()
