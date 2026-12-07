import unittest

from municipio.gestiona_board import parse_rows, read_board


def row(doc_id, title, category="Edictes"):
    return (f'<tr><td class="class_name">{title}</td>'
            '<td class="class_folderCode">EXP/1</td>'
            '<td class="class_folderName">Procediment genèric</td>'
            f'<td class="class_boardCategory">{category}</td>'
            '<td class="class_description">Publicació municipal</td>'
            '<td class="class_dateFrom">02/12/2026</td>'
            f'<a href="https://albatarrec.eadministracio.cat/preview-document/{doc_id}">document</a></tr>')


class AlbatarrecBoardTests(unittest.TestCase):
    board = "https://albatarrec.eadministracio.cat/board/"

    def test_parses_non_urbanism_notice_and_source_metadata(self):
        html = row("11111111-1111-4111-8111-111111111111", "Aprovació del pressupost", "Anuncis")
        [notice] = parse_rows(html, self.board)
        self.assertEqual(notice["titulo"], "Aprovació del pressupost")
        self.assertEqual(notice["categoria"], "Anuncis")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertEqual(notice["expediente"], "EXP/1")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_reads_more_results_page(self):
        id1 = "11111111-1111-4111-8111-111111111111"
        id2 = "22222222-2222-4222-8222-222222222222"
        page1 = ('<table>' + row(id1, "Edicte de pressupost") + '</table>'
                 '<a class="more_results" onclick="wicketAjaxGet(\"/next\")">Més</a>')
        page2 = '<table>' + row(id2, "Borsa de treball") + '</table>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return page1 if len(calls) == 1 else page2

        result = read_board(self.board, fetch=fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Edicte de pressupost", "Borsa de treball"])


if __name__ == "__main__":
    unittest.main()
