import unittest
from unittest.mock import patch

from municipio.adapters.cantimpalos import CantimpalosAyuntamientoAdapter, parse_plau_page
from municipio.gestiona_board import BoardResult


class CantimpalosAdapterTests(unittest.TestCase):
    def test_plau_parser_keeps_records_from_distinct_pages_and_dates(self):
        def page(doc_id, title, publication, agreement):
            return f'''<table class="cuadroAplicacion"><tr><th>head</th></tr>
            <tr><td>PU</td><td>NS</td><td>{publication}</td><td>{agreement}</td>
            <td>{title}</td><td><a href="/PlanPublica/openDocuIndice.do?cDocId={doc_id}">pdf</a></td></tr></table>'''
        first = parse_plau_page(page("7001", "Modificación puntual", "27/12/2017", "18/12/2017"))
        later = parse_plau_page(page("7002", "Aprobación inicial del plan", "01/12/2025", "28/11/2025"))
        self.assertEqual("cantimpalos-plau-7001", first[0]["id"])
        self.assertEqual("2017-12-27", first[0]["fecha_publicacion"])
        self.assertEqual("https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId=7002", later[0]["url"])
        self.assertNotEqual(first[0]["id"], later[0]["id"])

    def test_plau_keeps_a_public_record_without_a_file_or_document_date(self):
        source = '''<table class="cuadroAplicacion"><tr><th>head</th></tr>
        <tr><td>PU</td><td>PP</td><td></td><td></td><td>PP ZONA SURESTE</td><td></td></tr></table>'''
        row = parse_plau_page(source)[0]
        self.assertTrue(row["id"].startswith("cantimpalos-plau-row-"))
        self.assertIsNone(row["fecha_publicacion"])
        self.assertIsNone(row["documento_id"])

    def test_notice_adapter_keeps_non_urbanism_and_later_board_page(self):
        notices = [
            {"id": "notice-1", "titulo": "Bando matanzas domiciliarias", "url": "https://cantimpalos.sedelectronica.es/preview-document/a"},
            {"id": "notice-2", "titulo": "Anuncio padrón fiscal", "url": "https://cantimpalos.sedelectronica.es/preview-document/b"},
        ]
        result = BoardResult("https://cantimpalos.sedelectronica.es/board/", notices, clicks=1, truncated=False)
        adapter = CantimpalosAyuntamientoAdapter("cantimpalos")
        with patch("municipio.adapters.cantimpalos.read_board", return_value=result) as reader:
            captured = adapter.read_anuncios("https://cantimpalos.sedelectronica.es/board/")
        reader.assert_called_once_with("https://cantimpalos.sedelectronica.es/board/")
        self.assertEqual(1, captured.clicks)
        self.assertFalse(captured.truncated)
        self.assertEqual(2, len(captured.anuncios))
        self.assertIn("Bando matanzas domiciliarias", [row["titulo"] for row in captured.anuncios])


if __name__ == "__main__":
    unittest.main()
