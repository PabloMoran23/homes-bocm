import unittest
from collections import deque

from municipio.adapters.petres import PetresAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://petres.sedelectronica.es/board/"


def row(title, doc_id, category=""):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">document</a></td></tr>'
    )


class PetresAdapterTests(unittest.TestCase):
    def test_reads_non_urbanism_notice(self):
        adapter = PetresAyuntamientoAdapter("petres", {}, "https://petres.sedelectronica.es/")
        html = row("Bases proceso selectivo Administrativo", "11111111-1111-1111-1111-111111111111", "Empleo")
        # Parsing preserves a non-planning notice and its original category.
        from municipio.gestiona_board import parse_rows
        parsed = parse_rows(html, BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Bases proceso selectivo Administrativo")
        self.assertEqual(parsed[0]["categoria"], "Empleo")
        self.assertTrue(parsed[0]["url"].startswith("https://petres.sedelectronica.es/"))
        self.assertIsInstance(adapter, PetresAyuntamientoAdapter)

    def test_reads_multiple_pages(self):
        first_id = "11111111-1111-1111-1111-111111111111"
        second_id = "22222222-2222-2222-2222-222222222222"
        first = ('<table>' + row("Bando de fiestas", first_id) + '</table>'
                 '<a class="more_results" id="pager" href="#" onclick="wicketAjaxGet(\'/next\')">Más</a>')
        second = '<table>' + row("Aprobación de ordenanza", second_id, "Normativa") + '</table>'
        pages = deque([first, '<ajax-response><component id="rows"><![CDATA[' + second + ']]></component></ajax-response>'])

        def fetch(_request):
            return pages.popleft()

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _delay: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([item["titulo"] for item in result.anuncios], ["Bando de fiestas", "Aprobación de ordenanza"])


if __name__ == "__main__":
    unittest.main()
