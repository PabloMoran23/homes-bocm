import unittest

from municipio.gestiona_board import read_board


def _row(title, expediente):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">' + expediente + '</td></tr>'
    )


class RealBoardTests(unittest.TestCase):
    def test_reads_non_urban_notice_and_pagination(self):
        board = "https://real.sedelectronica.es/board/"
        first = (
            '<table id="AdvertisementBoardListPanel">' +
            _row("Convocatoria de empleo público", "2026/01") +
            '</table><a class="more_results" href="/next" '
            'onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>'
        )
        second = '<table>' + _row("Anuncio de padrón", "2026/02") + '</table>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("Convocatoria de empleo público", [r["titulo"] for r in result.anuncios])
        self.assertIn("Anuncio de padrón", [r["titulo"] for r in result.anuncios])


if __name__ == "__main__":
    unittest.main()
