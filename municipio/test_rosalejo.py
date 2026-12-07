import html
import unittest
import urllib.request

from municipio.adapters.rosalejo import RosalejoAyuntamientoAdapter
from municipio.gestiona_board import read_board


class RosalejoAdapterTests(unittest.TestCase):
    def test_planning_record_keeps_explicit_dates_and_official_document(self):
        source = """
        <div>Rosalejo</div><div>MÁS INFORMACIÓN</div>
        <table>
          <tr><th>Referencia</th><td>PGM.M-001</td></tr>
          <tr><th>Tipo de tramitación</th><td>Trámite ordinario</td></tr>
          <tr><th>Fecha AD</th><td>25/04/2013</td></tr>
          <tr><th>Nº de depósito</th><td>CC/032/2013</td></tr>
          <tr><th>Fecha de publicación AD</th><td>11/07/2013</td></tr>
          <tr><td><a href="https://doe.juntaex.es/pdfs/doe/2013/1330o/13061087.pdf">Publicación en DOE de la aprobación definitiva</a></td></tr>
        </table>
        """
        [record] = RosalejoAyuntamientoAdapter.parse_planning(source)
        self.assertEqual(record["fecha_aprob"], "2013-04-25")
        self.assertEqual(record["fecha_publicacion"], "2013-07-11")
        self.assertEqual(record["expediente"], "PGM.M-001")
        self.assertEqual(record["url_documento"], "https://doe.juntaex.es/pdfs/doe/2013/1330o/13061087.pdf")
        self.assertIsNone(record["fecha"])

    def test_planning_source_change_is_not_silently_empty(self):
        with self.assertRaises(ValueError):
            RosalejoAyuntamientoAdapter.parse_planning("<html>Rosalejo</html>")

    def test_municipal_archive_extracts_stable_entry_and_explicit_date(self):
        listing = '''<div class="portlet-asset-publisher"><a href="/tablon-de-anuncios/-/asset_publisher/x/content/id/123">Aviso general</a></div>'''
        [entry] = RosalejoAyuntamientoAdapter.parse_archive_listing(listing)
        record = RosalejoAyuntamientoAdapter.parse_archive_detail(
            '<div class="asset-content"><h1>Aviso general</h1><p>03 diciembre 2026</p>'
            '<a href="https://bop.dip-caceres.es/doc.pdf">Anuncio oficial</a></div>', entry
        )
        self.assertEqual(record["id"], "rosalejo-liferay-123")
        self.assertEqual(record["fecha_publicacion"], "2026-12-03")
        self.assertEqual(record["adjuntos"][0]["url"], "https://bop.dip-caceres.es/doc.pdf")

    def test_gestiona_pagination_keeps_non_urbanism_notice(self):
        def row(doc_id, title, category):
            return f'''<tr><td class="class_name"><a href="https://rosalejo.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
            <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
            <td class="class_boardCategory">{category}</td><td class="class_description">Public notice</td>
            <td class="class_dateFrom">02/12/2026</td></tr>'''

        first = '<table class="AdvertisementBoardListPanel">' + row(
            "11111111-1111-1111-1111-111111111111", "Ordenanza", "Normativa"
        ) + '</table><div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'next-page\')">Mostrar más</button></div>'
        second = '<table>' + row(
            "22222222-2222-2222-2222-222222222222", "Lista provisional de empleo", "Empleo público"
        ) + '</table><div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'last-page\')">Mostrar más</button></div>'
        final = '<ajax-response><component id="pager">' + html.escape(
            '<div id="pager" style="display:none"></div>'
        ) + '</component></ajax-response>'
        pages = [first, second, final]
        requests = []

        def fetch(request: urllib.request.Request) -> str:
            requests.append(request.full_url)
            return pages.pop(0)

        result = read_board("https://rosalejo.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(requests), 3)
        notices = {item["titulo"]: item for item in result.anuncios}
        self.assertIn("Lista provisional de empleo", notices)
        self.assertEqual(notices["Lista provisional de empleo"]["categoria"], "Empleo público")
        self.assertEqual(notices["Lista provisional de empleo"]["fecha_publicacion"], "2026-12-02")


if __name__ == "__main__":
    unittest.main()
