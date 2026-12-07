import unittest

from municipio.adapters.higuera_la_real import (
    parse_municipal_page,
    parse_planning_inventory,
    read_municipal_archive,
)


class HigueraLaRealAdapterTests(unittest.TestCase):
    def test_reads_all_pages_and_non_urban_notice(self):
        pages = {
            "https://higueralareal.es/tablon.php?ini=0": '''
                <a href="ver.php?pag=10">12-06-2025. AULA MATINAL VERANO 2025</a>
                <a class="page-link" href="/tablon.php?ini=10">2</a>
            ''',
            "https://higueralareal.es/tablon.php?ini=10": '''
                <a href="/ver.php?pag=11">10-06-2025. SELECCIÓN DE 4 PUESTOS DE SOCORRISTAS</a>
            ''',
            "https://higueralareal.es/ver.php?pag=10": '<div id="agrandar"><h3>Aula</h3><div class="descr"><p>Actividades de verano.</p></div></div>',
            "https://higueralareal.es/ver.php?pag=11": '<div id="agrandar"><h3>Selección</h3><div class="descr"><p>Cuatro puestos temporales.</p></div></div>',
        }
        visited = []

        def fake_fetch(url):
            visited.append(url)
            return pages[url]

        result = read_municipal_archive(fetch=fake_fetch)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if "SELECCIÓN" in row["titulo"])
        self.assertEqual(employment["fecha_publicacion"], "2025-06-10")
        self.assertIn("Cuatro puestos", employment["descripcion"])
        self.assertIn("https://higueralareal.es/tablon.php?ini=10", visited)

    def test_extracts_only_municipal_sitex_rows(self):
        html = '''<table>
          <tr id="figura_123"><td>BA/001/2023</td><td>09/01/2023</td><td>PGM.M-009</td><td>Higuera la Real</td><td>Vigente</td><td><a href="/SITEX/planeamiento?ptofigura=123">ver</a></td></tr>
          <tr id="figura_124"><td>BA/002/2023</td><td>10/01/2023</td><td>PGM.M-010</td><td>Otro municipio</td><td>Vigente</td><td><a href="/SITEX/planeamiento?ptofigura=124">ver</a></td></tr>
        </table>'''
        rows = parse_planning_inventory(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_registro"], "2023-01-09")
        self.assertEqual(rows[0]["url"], "https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=123")

    def test_dedicated_municipal_pagination_links_are_returned(self):
        rows, pages = parse_municipal_page(
            '<a href="/ver.php?pag=1">01-04-2026. AVISO</a><a class="page-link" href="/tablon.php?ini=10">2</a>',
            "https://higueralareal.es/tablon.php?ini=0",
        )
        self.assertEqual(rows[0]["titulo"], "AVISO")
        self.assertEqual(pages, ["https://higueralareal.es/tablon.php?ini=10"])


if __name__ == "__main__":
    unittest.main()
