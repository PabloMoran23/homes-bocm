import unittest

from municipio.gestiona_board import parse_rows, read_board


def row(doc_id, title):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">General</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class VillanuevaMesiaBoardTests(unittest.TestCase):
    board = "https://villanuevamesia.sedelectronica.es/board/"

    def test_non_urbanism_notice_is_preserved(self):
        html = row("11111111-1111-4111-8111-111111111111", "Lista definitiva de candidatos a jurado")
        records = parse_rows(html, self.board)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Lista definitiva de candidatos a jurado")
        self.assertEqual(records[0]["expediente"], "EXP-1")
        self.assertEqual(records[0]["categoria"], "General")
        self.assertTrue(records[0]["id"].startswith("gestiona-"))

    def test_reads_all_pages_and_deduplicates(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = ('<table>' + row(first_id, "Aviso municipal") + '</table>'
                 + '<a class="more_results" onclick="wicketAjaxGet(\'/more\')">Mostrar más</a>')
        second = '<ajax-response>' + row(first_id, "Aviso municipal") + row(second_id, "Convocatoria de empleo") + '</ajax-response>'

        def fetch(request):
            return first if request.full_url == self.board else second

        result = read_board(self.board, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({r["titulo"] for r in result.anuncios}, {"Aviso municipal", "Convocatoria de empleo"})


if __name__ == "__main__":
    unittest.main()
