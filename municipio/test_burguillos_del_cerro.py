import unittest

from municipio.gestiona_board import read_board


def row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">documento</a></td></tr>'
    )


class BurguillosNoticeCaptureTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_following_page(self):
        board = "https://burguillosdelcerro.sedelectronica.es/board/"
        first = (
            '<table id="AdvertisementBoardListPanel">' +
            row("11111111-1111-4111-8111-111111111111", "Bases auxiliar administrativo", "Empleo Público") +
            '</table><a class="more_results" href="#" onclick="wicketAjaxGet(\'/more-1\')">Más publicaciones</a>'
        )
        second = '<table>' + row("22222222-2222-4222-8222-222222222222", "Bando de fiestas", "Anuncios") + '</table>'
        responses = iter([first, second])

        result = read_board(board, fetch=lambda request: next(responses), delay_s=0, sleep=lambda _: None)

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertEqual(result.anuncios[1]["titulo"], "Bando de fiestas")
        self.assertTrue(all(item["url"].startswith("https://burguillosdelcerro.sedelectronica.es/") for item in result.anuncios))


if __name__ == "__main__":
    unittest.main()
