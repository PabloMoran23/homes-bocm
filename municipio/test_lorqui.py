import unittest

from municipio.adapters.lorqui import BOARD_URL, _next_page, parse_notice_page


class LorquiBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_and_attachment_metadata(self):
        page = r'''<script>
listaJS[j] = ['472','11654/2025','','','LISTADO PROVISIONAL DE ADMITIDOS Y EXCLUIDOS Proceso selectivo dos plazas auxiliar administrativo OEP 2024','','02/12/2026 08:18','22/12/2027 08:18','Alcaldía','','','4510/2025',''];
dHtml += "<a onclick=\"verDoc(614283);\">Publicación</a>";
</script>'''
        rows = parse_notice_page(page)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertIn("Proceso selectivo", row["titulo"])
        self.assertEqual(row["fecha_publicacion"], "2026-12-02")
        self.assertEqual(row["fecha_fin"], "2027-12-22")
        self.assertEqual(row["expediente"], "4510/2025")
        self.assertTrue(row["adjuntos"][0].startswith("https://"))

    def test_pagination_link_is_followed_and_loops_are_not_created(self):
        first = '<a href="/web/tablonEdictos.do?pagina=2&entidad=30025">Siguiente</a>'
        self.assertEqual(
            _next_page(first, 1),
            "https://sede.lorqui.regiondemurcia.es/web/tablonEdictos.do?pagina=2&entidad=30025",
        )
        self.assertIsNone(_next_page(first, 2))
        self.assertIsNone(_next_page('<a href="?pagina=2">Anterior</a>', 2))


if __name__ == "__main__":
    unittest.main()
