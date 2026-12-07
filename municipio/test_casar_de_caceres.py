import unittest

from municipio.gestiona_board import read_board
from municipio.adapters.casar_de_caceres import parse_planning


def notice(doc_id, title, category):
    return (f'<tr><td class="class_name">{title}</td>'
            f'<td class="class_boardCategory">{category}</td>'
            f'<td class="class_folderCode">EXP-1</td>'
            f'<a href="/preview-document/{doc_id}">ver</a></tr>')


class CasarDeCaceresTests(unittest.TestCase):
    def test_shared_gestionea_reader_keeps_non_urbanism_and_paginates(self):
        first = (notice("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo Público")
                 + '<a class="more_results" href="javascript:wicketAjaxGet(\'/next\')">Más</a>')
        second = notice("00000000-0000-0000-0000-000000000002", "Ayuda municipal", "Ayudas y Subvenciones")
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://casardecaceres.sedelectronica.es/board/", fetch=fetch, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Empleo Público", "Ayudas y Subvenciones"})
        self.assertEqual(len(calls), 2)

    def test_sitex_planning_dates_are_iso(self):
        page = """<h1>Casar de Cáceres Plan General Municipal</h1><table><tr><td>Estado</td><td>Vigente</td></tr></table>
        <table><tr><th>TRÁMITES</th></tr><tr><td>25/05/2023</td><td>Aprobación definitiva</td></tr>
        <tr><td>11/03/2024</td><td>Publicación en DOE de la aprobación definitiva</td></tr></table>"""
        rows = parse_planning(page)
        self.assertEqual(rows[0]["fecha"], "2024-03-11")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-03-11")
        self.assertEqual(rows[0]["tramites"][0]["fecha"], "2023-05-25")


if __name__ == "__main__":
    unittest.main()
