import unittest

from municipio.adapters.val_do_dubra import BOARD_URL, ValDoDubraAyuntamientoAdapter, parse_board_page


PAGE_ONE = '''
<div class="noticia top40">
  <h3><a href="/sxc/gl/informacion/tablon/2026/ANUNCIO_PROG_20260102100000111.html">EMPREGO</a></h3>
  <p class="fecha">02/01/2026</p>
  <p>Lista provisional de persoas admitidas para unha praza de auxiliar.</p>
</div>
<div id="pagination"><a class="page-link" href="/sxc/gl/informacion/tablon/index.html?page=1">1</a>
<a class="page-link" href="/sxc/gl/informacion/tablon/index.html?page=2">2</a></div>
'''
PAGE_TWO = '''
<div class="noticia top40">
  <h3><a href="/sxc/gl/informacion/tablon/2025/ANUNCIO_PROG_20251210123000222.html">ORZAMENTO</a></h3>
  <p class="fecha">10/12/2025</p>
  <p>Aprobación inicial da modificación orzamentaria.</p>
</div>
<div id="pagination"><a class="page-link" href="/sxc/gl/informacion/tablon/index.html?page=1">1</a>
<a class="page-link" href="/sxc/gl/informacion/tablon/index.html?page=2">2</a></div>
'''


class ValDoDubraAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_category_and_date(self):
        rows, _ = parse_board_page(PAGE_ONE, BOARD_URL)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["categoria"], "EMPREGO")
        self.assertEqual(row["fecha_publicacion"], "2026-01-02")
        self.assertIn("auxiliar", row["descripcion"])
        self.assertTrue(row["url"].startswith("https://"))

    def test_all_exposed_pages_are_discovered_and_have_distinct_notices(self):
        rows_one, pages_one = parse_board_page(PAGE_ONE, BOARD_URL)
        rows_two, pages_two = parse_board_page(PAGE_TWO, BOARD_URL + "?page=2")
        self.assertEqual(pages_one, {1, 2})
        self.assertEqual(pages_two, {1, 2})
        merged = {row["id"]: row for row in rows_one + rows_two}
        self.assertEqual(len(merged), 2)
        self.assertEqual({row["categoria"] for row in merged.values()}, {"EMPREGO", "ORZAMENTO"})
        self.assertNotEqual(*merged.keys())

    def test_detail_title_description_expediente_and_attachments_exclude_footer(self):
        source = '''<h2>Aprobación inicial dunha ordenanza municipal</h2>
        <p class="top40">Exposición pública do proxecto.</p>
        <div class="article"><p>EXP: 2026/G013/000001</p><p>Prazo de alegacións segundo anuncio.</p>
        <a href="/sxc/export/sites/valdodubra/recursos/downloads/Tablon/2026/anexo.pdf">Anuncio oficial.pdf</a></div>
        <footer><p>As miñas xestións Portal de Transparencia</p></footer>'''
        base = {"titulo": "URBANISMO", "categoria": "URBANISMO", "url": "https://sede.valdodubra.gal/test"}
        row = ValDoDubraAyuntamientoAdapter.parse_notice_detail(source, base, base["url"])
        self.assertEqual(row["titulo"], "Aprobación inicial dunha ordenanza municipal")
        self.assertEqual(row["categoria"], "URBANISMO")
        self.assertEqual(row["expediente"], "2026/G013/000001")
        self.assertNotIn("Portal de Transparencia", row["descripcion"])
        self.assertEqual(row["adjuntos"][0]["url"], "https://sede.valdodubra.gal/sxc/export/sites/valdodubra/recursos/downloads/Tablon/2026/anexo.pdf")

    def test_siotuga_current_plan_record(self):
        fixture = '''<table><tr><td>15088</td><td>Val do Dubra</td><td>Normas subsidiarias de planeamento</td><td>1997-04-15</td><td>Planeamento xeral non adaptado á LOUG</td><td><a href="inventario.php?inv=1&amp;idconcello=15088">inventario</a></td><td><a href="#" class="wmsGetter">WMS</a></td></tr></table>'''
        row = ValDoDubraAyuntamientoAdapter.parse_planning(fixture)[0]
        self.assertEqual(row["fecha_aprob"], "1997-04-15")
        self.assertEqual(row["codigo_ine"], "15088")
        self.assertIsNone(row["geometry"])


if __name__ == "__main__":
    unittest.main()
