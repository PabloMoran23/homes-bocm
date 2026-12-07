import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://campolameiro.sedelectronica.gal/board/"


def row(doc_id, title, category, date):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class CampoLameiroBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata(self):
        page = row("11111111-1111-4111-8111-111111111111", "Convocatoria de emprego", "Emprego", "03/12/2026")
        parsed = parse_rows(page, BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Convocatoria de emprego")
        self.assertEqual(parsed[0]["categoria"], "Emprego")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(parsed[0]["url"], "https://campolameiro.sedelectronica.gal/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_collects_multiple_pages(self):
        id1 = "11111111-1111-4111-8111-111111111111"
        id2 = "22222222-2222-4222-8222-222222222222"
        first = '<table>' + row(id1, "Acta", "Goberno", "01/12/2026") + '</table>' + \
            '<a class="more_results" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>'
        second = '<table>' + row(id2, "Subvención", "Axudas", "02/12/2026") + '</table>'
        responses = iter([first, second])
        result = read_board(BOARD, fetch=lambda request: next(responses), delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["titulo"] for notice in result.anuncios}, {"Acta", "Subvención"})


if __name__ == "__main__":
    unittest.main()
