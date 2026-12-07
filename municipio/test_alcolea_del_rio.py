import unittest

from municipio.adapters.alcolea_del_rio import parse_legacy_board, parse_pbom_page
from municipio.gestiona_board import parse_rows, read_board


class AlcoleaBoardParserTests(unittest.TestCase):
    def test_legacy_board_keeps_non_urbanism_notice_and_document_metadata(self):
        page = '''<table class="tablaGrid"><tr><th>CodigoEntidad</th><th>Referencia</th><th>DescripcionAsunto</th></tr>
        <tr><td>41006</td><td>489</td><td>LISTADO BIENAL DE CANDIDATOS A JURADOS</td>
        <td><a href="/tablon-1.0/servlet/obtenerAnuncio?idAnuncio=abc">Documento</a></td><td>C</td>
        <td>Exposición pública</td><td>Secretaría</td><td>10/01/2025 10:49:44</td><td>hash</td>
        <td>permanente</td><td>10/02/2027</td></tr></table>'''
        rows = parse_legacy_board(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "LISTADO BIENAL DE CANDIDATOS A JURADOS")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-01-10")
        self.assertEqual(rows[0]["url"], "https://sede.alcoleadelrio.es/tablon-1.0/servlet/obtenerAnuncio?idAnuncio=abc")

    def test_pbom_inventory_keeps_official_planning_documents(self):
        page = '''<main><a href="/.galleries/documentos-pbom/CONSULTA-PUBLICA-PREVIA-PBOM-ALCOLEA1.pdf">Consulta Pública previa PBOM</a>
        <a href="/.galleries/documentos-pbom/001_PROVIDENCIA-ALCALDIA-Impulso_F1.pdf">Providencia Alcaldía</a></main>'''
        rows = parse_pbom_page(page)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row["url"].startswith("https://www.alcoleadelrio.es/") for row in rows))

    def test_gestiona_rows_can_be_collected_from_multiple_pages(self):
        row1 = '''<tr><td class="class_name">Notice one</td><td class="class_description">General</td>
        <td class="class_dateFrom">01/02/2025</td><td><a href="/preview-document/11111111-1111-1111-1111-111111111111">Open</a></td></tr>'''
        row2 = '''<tr><td class="class_name">Notice two</td><td class="class_description">Employment</td>
        <td class="class_dateFrom">02/02/2025</td><td><a href="/preview-document/22222222-2222-2222-2222-222222222222">Open</a></td></tr>'''
        board = "https://alcoleadelrio.sedelectronica.es/board/"
        first = ('<div id="results"><table>' + row1 + '</table></div>'
                 "<a class=\"more_results\" onclick=\"wicketAjaxGet('/next')\">Mostrar más</a>")
        second = '<ajax-response><component id="results">' + row2 + '</component></ajax-response>'
        responses = {board: first, "https://alcoleadelrio.sedelectronica.es/next": second}

        def fetch(request):
            return responses[request.full_url]

        result = read_board(board, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Notice one", "Notice two"})


if __name__ == "__main__":
    unittest.main()
