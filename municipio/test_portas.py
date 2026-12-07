import unittest
from unittest.mock import patch

from municipio.adapters.portas import PortasAyuntamientoAdapter, parse_planning_records
from municipio.gestiona_board import read_board


BOARD = "https://portas.sedelectronica.gal/board/"


def row(doc_id, title, category="", published=""):
    return f'''<tr><td class="class_name"><a href="https://portas.sedelectronica.gal/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode"></td><td class="class_folderName">Procedemento</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descrición</td>
    <td class="class_dateFrom">{published}</td></tr>'''


class PortasAdapterTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_across_wicket_pages(self):
        first = row("11111111-1111-4111-8111-111111111111", "Oferta de emprego público", "Emprego", "04/12/2026")
        second = row("22222222-2222-4222-8222-222222222222", "Actividades de Nadal", "Cultura", "05/12/2026")
        page1 = f'''<table><tr class="class_name"></tr>{first}</table>
        <div class="more_results" id="id1"><a onclick="wicketAjaxGet('/next-page')">Máis</a></div>'''
        page2 = f'<ajax-response><component id="results"><![CDATA[{second}]]></component></ajax-response>'
        responses = iter([page1, page2])

        def fetch(_request):
            return next(responses)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _delay: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        non_urbanism = next(item for item in result.anuncios if item["titulo"] == "Oferta de emprego público")
        self.assertEqual(non_urbanism["categoria"], "Emprego")
        self.assertEqual(non_urbanism["fecha_publicacion"], "2026-12-04")
        self.assertTrue(non_urbanism["url"].startswith("https://"))

    def test_parses_verified_siotuga_record_without_inferred_dates(self):
        page = "<input type='hidden' id='token' name='token' value='fixture-token'>"
        payload = '[{"id":"28666","docnome":"CE PXOM","figura":"Plan Xeral de Ordenación Municipal","fechaaddef":"2024-07-22","fechabop":"2024-12-11","fechadog":null}]'
        row_data = parse_planning_records(page, payload)[0]
        self.assertEqual(row_data["id"], "portas-siotuga-28666")
        self.assertEqual(row_data["fecha_aprob"], "2024-07-22")
        self.assertIsNone(row_data["boletin_dog"])

    def test_adapter_delegates_to_shared_reader(self):
        adapter = PortasAyuntamientoAdapter("portas", {})
        expected = object()
        with patch("municipio.adapters.portas.read_board", return_value=expected) as reader:
            self.assertIs(adapter.read_anuncios(BOARD), expected)
            reader.assert_called_once_with(BOARD, delay_s=0.4)


if __name__ == "__main__":
    unittest.main()
