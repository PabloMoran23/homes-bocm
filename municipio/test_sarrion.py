import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


class SarrionBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urban_notice(self):
        first = '''<table><tr><td class="class_name">Anuncio de aprobación inicial del presupuesto</td>
          <td class="class_folderCode">450/2026</td><td class="class_dateFrom">01/12/2026</td>
          <td class="class_boardCategory">Anuncios</td></tr></table>
          <a class="more_results" onclick="wicketAjaxGet('/next-page')">Mostrar más</a>'''
        second = '''<table><tr><td class="class_name">Lista definitiva de candidatos a jurado</td>
          <td class="class_folderCode">12/2026</td><td class="class_dateFrom">10/01/2026</td>
          <td class="class_boardCategory">Anuncios</td></tr></table>'''
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(
            "https://sarrion.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "Lista definitiva de candidatos a jurado")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-01-10")
        self.assertEqual(len(requested), 2)


if __name__ == "__main__":
    unittest.main()
