import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://aytomolledo.sedelectronica.es/board/"


def row(title, category, doc_id, date):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">12/2026</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class MolledoBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = row("Calendario tributario", "Bandos", "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", "04/12/2025")
        [notice] = parse_rows(html, BOARD)
        self.assertEqual(notice["titulo"], "Calendario tributario")
        self.assertEqual(notice["categoria"], "Bandos")
        self.assertEqual(notice["fecha_publicacion"], "2025-12-04")
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_reader_follows_wicket_pagination(self):
        first = (
            row("Convocatoria de empleo", "Empleo", "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", "01/02/2026")
            + '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/more?page=1\')">Mostrar más</a>'
        )
        second = row("Calendario tributario", "Bandos", "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb", "04/12/2025")
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else '<ajax-response><component id="rows"><![CDATA[' + second + ']]></component></ajax-response>'

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["categoria"] for x in result.anuncios], ["Empleo", "Bandos"])
        self.assertEqual(len({x["id"] for x in result.anuncios}), 2)


if __name__ == "__main__":
    unittest.main()
