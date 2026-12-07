import unittest

from municipio.gestiona_board import read_board


class RamalesGestionaReaderTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_following_page(self):
        board = "https://ramalesdelavictoria.sedelectronica.es/board/"
        first = '''<table><tr><td class="class_name">Anuncio convocatoria del pleno</td><td class="class_folderCode">PLN/2026/7</td><td class="class_description">Pleno extraordinario</td><td class="class_dateFrom">03/12/2026</td><td class="class_folderName">Convocatoria de El Pleno</td><td class="class_boardCategory">Anuncios</td></tr></table><a class="more_results" href="/next" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = '''<table><tr><td class="class_name">Aprobación padrón de tasas</td><td class="class_folderCode">674/2026</td><td class="class_description">Tasas municipales</td><td class="class_dateFrom">05/12/2026</td><td class="class_folderName">Gestión fiscal</td><td class="class_boardCategory">Anuncios</td></tr></table>'''
        responses = iter((first, second))
        result = read_board(board, fetch=lambda request: next(responses), delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(result.anuncios[1]["titulo"], "Aprobación padrón de tasas")


if __name__ == "__main__":
    unittest.main()
