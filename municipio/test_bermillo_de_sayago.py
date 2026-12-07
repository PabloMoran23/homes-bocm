import unittest
from urllib.request import Request

from municipio.adapters.bermillo_de_sayago import BermilloDeSayagoAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://bermillodesayago.sedelectronica.es/board/"


def row(doc_id, title, category="Anuncios"):
    return (f'<tr><td class="class_name">{title}</td>'
            '<td class="class_folderCode">EXP/1</td>'
            '<td class="class_folderName">Secretaría</td>'
            f'<td class="class_boardCategory">{category}</td>'
            f'<td class="class_description">{title}</td>'
            '<td class="class_dateFrom">07/12/2026</td>'
            f'<td><a href="/preview-document/{doc_id}">ver</a></td></tr>')


class BermilloAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        markup = row("60407de4-d160-4a43-a819-0929776e9dc4", "EDICTO INMATRICULACIÓN", "Anuncios")
        from municipio.gestiona_board import parse_rows
        records = parse_rows(markup, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "EDICTO INMATRICULACIÓN")
        self.assertEqual(records[0]["categoria"], "Anuncios")

    def test_reader_follows_pagination_and_deduplicates(self):
        first_row = row("60407de4-d160-4a43-a819-0929776e9dc4", "Aviso municipal")
        second_row = row("4b1018e7-9d3a-4a5b-aa77-d6d782f5f20f", "Resolución empleo")
        more_url = "https://bermillodesayago.sedelectronica.es/board/?wicket:interface=next"
        first = (f'<div id="pager"><a class="more_results" href="#" '
                 f'onclick="wicketAjaxGet(\'{more_url}\');">Mostrar más</a></div>{first_row}')
        # Wicket sends the replacement panel as escaped HTML within XML.
        second = ('<ajax-response><component id="rows"><![CDATA[' + second_row +
                  ']]></component><component id="pager"><![CDATA['
                  '<div id="pager" style="display:none"></div>]]></component></ajax-response>')
        calls = []

        def fetch(request: Request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Aviso municipal", "Resolución empleo"])

    def test_planning_inventory_has_public_document_links_without_inferred_dates(self):
        markup = ('<h4><u>MODIFICACION PUNTUAL DE LAS NORMAS URBANISTICAS MUNICIPALES</u></h4>'
                  '<a href="images/urbanistica/PLAN.pdf">Plan</a>')
        rows = BermilloDeSayagoAyuntamientoAdapter.parse_planning(markup)
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertEqual(rows[0]["documentos"][0]["url"],
                         "https://aytobermillodesayago.es/images/urbanistica/PLAN.pdf")


if __name__ == "__main__":
    unittest.main()
