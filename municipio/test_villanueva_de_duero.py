import unittest

from municipio.adapters.villanueva_de_duero import parse_planning_csv
from municipio.gestiona_board import parse_rows, read_board


class VillanuevaDeDueroAdapterTests(unittest.TestCase):
    def test_planning_inventory_row(self):
        content = (
            '"Código\nmun.";Provincia;Municipio;"Tipo de \nplaneam.";'
            '"Año aprobación Plan";"Fecha actualización\nmapa SIUCyL";'
            '"Enlace_ mapa";Enlace_PLAU;Hab2025;Supkm2\n'
            '47218;VALLADOLID;Villanueva de Duero;NUM;2007;01/12/2026;'
            'https://idecyl.jcyl.es/siur/index.html?id=47218;'
            'http://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do;1263;37,4\n'
        )
        record = parse_planning_csv(content)[0]
        self.assertEqual(record["codigo_ine"], "47218")
        self.assertEqual(record["tipo"], "NUM")
        self.assertEqual(record["anio_aprobacion"], "2007")
        self.assertEqual(record["fecha_actualizacion_mapa"], "2026-12-01")
        self.assertIsNone(record["fecha_publicacion"])

    def test_non_urbanism_notice_is_preserved(self):
        html = '''<table><tr><td class="class_name">NUMERO DE ELECTORES A 1 DE OCTUBRE DE 2026</td>
        <td class="class_folderCode">343/2026</td><td class="class_folderName">Padrón Municipal de Habitantes</td>
        <td class="class_boardCategory">Anuncios</td><td class="class_description">Número de electores</td>
        <td class="class_dateFrom">11/11/2026</td><td class="class_endDate"></td>
        <td><a href="/preview-document/4ca4b4c7-1ff8-4019-ab30-902bec0eeb90">documento</a></td></tr></table>'''
        rows = parse_rows(html, "https://villanuevadeduero.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertIn("NUMERO DE ELECTORES", rows[0]["titulo"])
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["procedimiento"], "Padrón Municipal de Habitantes")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-11")

    def test_shared_gestione_reader_follows_pagination(self):
        board_url = "https://villanuevadeduero.sedelectronica.es/board/"

        def row(title, doc_id, code):
            return (
                '<tr><td class="class_name">' + title + '</td>'
                '<td class="class_folderCode">' + code + '</td>'
                '<td class="class_folderName">Avisos</td>'
                '<td class="class_boardCategory">Anuncios</td>'
                '<td class="class_description">' + title + '</td>'
                '<td><a href="/preview-document/' + doc_id + '">doc</a></td></tr>'
            )

        first = (
            '<table>' + row("Aviso uno", "11111111-1111-1111-1111-111111111111", "1/2026") + '</table>'
            '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = (
            '<ajax-response><component id="id">' + row(
                "Aviso dos", "22222222-2222-2222-2222-222222222222", "2/2026"
            ) + '</component></ajax-response>'
        )
        requested = []

        def fetch(request):
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(board_url, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requested, [board_url, "https://villanuevadeduero.sedelectronica.es/next-page"])


if __name__ == "__main__":
    unittest.main()
