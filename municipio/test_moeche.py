import unittest

from municipio.gestiona_board import read_board
from municipio.adapters.moeche import parse_planning_inventory


FIRST_PAGE = '''<table class="AdvertisementBoardListPanel">
<tr><td class="class_name">Anuncio de cobranza SAF</td><td class="class_folderCode">26/2026</td>
<td class="class_folderName">Servizos Sociais</td><td class="class_boardCategory">Anuncios</td>
<td class="class_description">Publicación fiscal</td><td class="class_dateFrom">16/11/2026</td>
<a href="/preview-document/11111111-1111-4111-8111-111111111111">documento</a></tr>
<div class="more_results" id="pager"><button onclick="wicketAjaxGet('/next')">Máis</button></div></table>'''
SECOND_PAGE = '''<ajax-response><component id="rows"><![CDATA[
<tr><td class="class_name">Resolución da bolsa de emprego</td><td class="class_folderCode">510/2026</td>
<td class="class_folderName">Seleccións de Persoal</td><td class="class_boardCategory">Emprego Público</td>
<td class="class_description">Aprobación da proposta do tribunal</td><td class="class_dateFrom">29/09/2026</td>
<a href="/preview-document/22222222-2222-4222-8222-222222222222">documento</a></tr>
]]></component></ajax-response>'''


class MoecheAdapterTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_approval_date(self):
        html = '''<table><tr><th>INE</th><th>Municipio</th><th>Figura</th><th>Fecha aprobación</th><th>Estado</th></tr>
        <tr><td>15049</td><td>Moeche</td><td>Normas subsidiarias de planeamiento</td><td>1996-10-24</td>
        <td>Planeamiento general no adaptado a la LOUG</td></tr></table>'''
        row = parse_planning_inventory(html)[0]
        self.assertEqual(row["fecha_aprob"], "1996-10-24")
        self.assertEqual(row["codigo_ine"], "15049")

    def test_shared_board_reader_collects_non_urbanism_notice_across_pages(self):
        urls = []

        def fetch(request):
            urls.append(request.full_url)
            return FIRST_PAGE if len(urls) == 1 else SECOND_PAGE

        result = read_board("https://moeche.sedelectronica.gal/board", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(urls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-16")
        self.assertEqual(result.anuncios[1]["categoria"], "Emprego Público")
        self.assertIn("/preview-document/", result.anuncios[1]["url"])


if __name__ == "__main__":
    unittest.main()
