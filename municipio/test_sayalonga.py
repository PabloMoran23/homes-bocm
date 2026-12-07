import unittest
from unittest.mock import patch

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://sayalonga.sedelectronica.es/board/"


def row(doc_id, title, category=""):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/board/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class SayalongaBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_category(self):
        html = row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo público", "Empleo")
        result = parse_rows(html, BOARD)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(result[0]["categoria"], "Empleo")
        self.assertTrue(result[0]["url"].startswith("https://sayalonga.sedelectronica.es/"))

    def test_reader_follows_show_more_and_deduplicates(self):
        first = (
            '<table id="AdvertisementBoardListPanel"><tbody>'
            + row("11111111-1111-4111-8111-111111111111", "Convocatoria empleo", "Empleo")
            + '</tbody></table><a class="more_results" id="more" href="/more" '
              'onclick="wicketAjaxGet(\'/more\')">Mostrar más</a>'
        )
        second = ('<ajax-response>' + row("22222222-2222-4222-8222-222222222222", "Aprobación ordenanza", "Normativa") + '</ajax-response>')
        responses = iter([first, second])

        def fake_fetch(request):
            return next(responses)

        with patch("municipio.gestiona_board._opener"):
            result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Convocatoria empleo", "Aprobación ordenanza"])


if __name__ == "__main__":
    unittest.main()
