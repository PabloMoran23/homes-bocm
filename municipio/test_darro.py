"""Deterministic tests for the shared Darro Gestiona notice capture."""
import unittest

from municipio.gestiona_board import read_board


BOARD = "https://darro.sedelectronica.es/board/"


class GestionaPaginationTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_follows_next_page(self):
        first = '''<table id="AdvertisementBoardListPanel"><tbody>
        <tr><td class="class_name">Anuncio de aprobación inicial</td>
        <td class="class_folderCode">2026/01</td>
        <td class="class_boardCategory">Hacienda</td>
        <td class="class_dateFrom">26/10/2026</td></tr></tbody></table>
        <a class="more_results" onclick="wicketAjaxGet('?wicket:interface=next')">Mostrar más</a>'''
        second = '''<ajax-response><component id="rows"><![CDATA[
        <tr><td class="class_name">Convocatoria de empleo público</td>
        <td class="class_folderCode">2026/02</td>
        <td class="class_boardCategory">Empleo</td>
        <td class="class_endDate">30/11/2026</td></tr>
        ]]></component></ajax-response>'''
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Anuncio de aprobación inicial", "Convocatoria de empleo público",
        ])
        self.assertEqual(result.anuncios[0]["categoria"], "Hacienda")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-10-26")
        self.assertEqual(result.anuncios[1]["fecha_fin"], "2026-11-30")
        self.assertTrue(all(row["id"].startswith("gestiona-") for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
