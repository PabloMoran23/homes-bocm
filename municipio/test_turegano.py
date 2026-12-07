import unittest
from unittest.mock import patch

from municipio.adapters.turegano import (
    BOARD_URL,
    TureganoAyuntamientoAdapter,
    parse_planning_inventory,
)
from municipio.gestiona_board import read_board


class TureganoAdapterTests(unittest.TestCase):
    def test_planning_inventory_preserves_dates_type_and_stable_links(self):
        html = """<table><tr>
        <td><span title="Planeamiento urbanístico">PU</span></td>
        <td><span title="Plan General de Ordenación Urbana">PGOU</span></td>
        <td><a onclick="doGoBoletin('12345', '40208-PU-20200102-12345')">02/01/2020</a></td>
        <td>15/12/2019</td><td>MODIFICACIÓN PUNTUAL DEL PGOU</td>
        <td><a href="/PlanPublica/ldoc_files.do?cDocId=12345">PDF</a></td>
        </tr></table>"""
        rows = parse_planning_inventory(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2020-01-02")
        self.assertEqual(rows[0]["fecha_acuerdo"], "2019-12-15")
        self.assertEqual(rows[0]["instrumento"], "PGOU")
        self.assertEqual(rows[0]["id"], "turegano-plau-12345")

    def test_live_reader_contract_handles_non_urban_notice_and_pagination(self):
        def board_row(doc_id, title, date):
            return f'''<tr><td class="class_name"><a href="https://turegano.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
            <td class="class_dateFrom">{date}</td></tr>'''

        first_id = "00000000-0000-0000-0000-000000000001"
        second_id = "00000000-0000-0000-0000-000000000002"
        ajax_url = "?x=next-page-token"
        first = (
            '<table><tbody>'
            + board_row(first_id, "Anuncio bolsa", "27/11/2026")
            + '</tbody></table><div class="more_results" id="pager">'
            + f'<a onclick="wicketAjaxGet(\'{ajax_url}\')">Más publicaciones</a></div>'
        )
        second = '<ajax-response><component id="rows"><![CDATA[' + (
            '<table><tbody>'
            + board_row(second_id, "Aprobación ordenanza", "20/11/2026")
            + '</tbody></table>'
        ) + ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'

        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD_URL, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["titulo"], "Anuncio bolsa")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-27")
        self.assertEqual(result.anuncios[1]["titulo"], "Aprobación ordenanza")

    def test_adapter_delegates_to_shared_gestiona_reader(self):
        adapter = TureganoAyuntamientoAdapter("turegano")
        expected = object()
        with patch("municipio.adapters.turegano.read_board", return_value=expected) as reader:
            self.assertIs(adapter.read_anuncios(BOARD_URL), expected)
            reader.assert_called_once_with(BOARD_URL)


if __name__ == "__main__":
    unittest.main()
