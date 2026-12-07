import unittest

from municipio.adapters.doninos_de_salamanca import DoninosDeSalamancaAyuntamientoAdapter
from municipio.gestiona_board import read_board


class DoninosPlanningParserTests(unittest.TestCase):
    def test_inventory_keeps_source_dates_and_download_links(self):
        page = """<h2>Planeamiento general</h2><table>
        <tr><th>Nombre</th><th>Fecha Publicación</th><th>Descarga</th></tr>
        <tr><td>Modificación puntual</td><td>Tue Jun 23 14:22:00 CEST 2026</td>
        <td><a href="/docs/plan.pdf#view">Documento</a></td></tr></table>"""
        rows = DoninosDeSalamancaAyuntamientoAdapter.parse_inventory(page, "https://example.test/urbanismo/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-06-23")
        self.assertEqual(rows[0]["categoria"], "Planeamiento general")
        self.assertEqual(rows[0]["documentos"][0]["url"], "https://example.test/docs/plan.pdf")

    def test_homepage_notice_panel_is_parsed_as_a_supplemental_list(self):
        page = """<h2>Tablón de anuncios</h2><div class="panel-group">
        <div class="panel"><div class="panel-title"><a>Ayuda municipal</a></div>
        <div class="panel-collapse"><a href="/ayudas/bases">Detalle del anuncio</a></div></div>
        </div>"""
        rows = DoninosDeSalamancaAyuntamientoAdapter.parse_home_board(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Ayuda municipal")
        self.assertEqual(rows[0]["url"], "https://ayto-doninos.com/ayudas/bases")
        self.assertNotIn("fecha_publicacion", rows[0])


class GestionaBoardCaptureTests(unittest.TestCase):
    @staticmethod
    def _row(title, category, doc_id):
        return (f'<tr><td class="class_name">{title}</td>'
                f'<td class="class_boardCategory">{category}</td>'
                f'<td><a href="/preview-document/{doc_id}">ver</a></td></tr>')

    def test_non_urbanism_notice_is_kept_across_pages(self):
        first = ("<table>" + self._row("Plan publicado", "Urbanismo", "11111111-1111-1111-1111-111111111111")
                 + "</table><a class=\"more_results\" href=\"#\" "
                 "onclick=\"wicketAjaxGet('/board/page2')\">Mostrar más</a>")
        second = "<table>" + self._row(
            "Convocatoria de empleo", "Empleo Público", "22222222-2222-2222-2222-222222222222"
        ) + "</table>"
        responses = iter([first, second])
        result = read_board(
            "https://doninosdesalamanca.sedelectronica.es/board/",
            fetch=lambda _request: next(responses),
            sleep=lambda _delay: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("Empleo Público", [row.get("categoria") for row in result.anuncios])


if __name__ == "__main__":
    unittest.main()
