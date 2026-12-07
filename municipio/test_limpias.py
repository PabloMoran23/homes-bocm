import unittest

from municipio.adapters.limpias import parse_listing


class LimpiasListingTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_metadata(self):
        html = '''<table id="GridView"><tr class="selec" onclick="window.open('dlgVerDetalleAnuncio.aspx?sesionId=x&amp;numint=AB12','_self')">
        <td>26/01/2026 12:13:01</td><td>Aprobación definitiva del presupuesto general 2026</td><td>Alcaldía</td><td>Anuncio</td></tr></table>'''
        rows, next_url = parse_listing(html, "https://example.test/board")
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aprobación definitiva del presupuesto general 2026")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-01-26")
        self.assertEqual(rows[0]["procedencia"], "Alcaldía")
        self.assertEqual(rows[0]["categoria"], "Anuncio")

    def test_exposes_next_page(self):
        html = '''<table id="GridView"><tr class="selec" onclick="window.open('dlgVerDetalleAnuncio.aspx?numint=AB12','_self')">
        <td>08/01/2026</td><td>Ordenanza fiscal</td><td>Alcaldía</td><td>Anuncio</td></tr></table>
        <div class="pagination"><a href="?page=2">Siguiente</a></div>'''
        rows, next_url = parse_listing(html, "https://example.test/board")
        self.assertEqual(len(rows), 1)
        self.assertEqual(next_url, "https://example.test/board?page=2")


if __name__ == "__main__":
    unittest.main()
