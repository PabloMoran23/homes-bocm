import unittest

from municipio.adapters.toques import BOARD, parse_detail, parse_listing


class ToquesParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = '''<div class="noticia"><h3><a href="/sxc/gl/informacion/tablon/2026/ANUNCIO_PROG_1.html">secretaria</a></h3>
        <p class="fecha">09/10/2026</p><p>Acta Tribunal de selección para a contratación dun peón forestal</p></div>'''
        rows, pages, total = parse_listing(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Acta Tribunal de selección para a contratación dun peón forestal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-09")
        self.assertEqual(pages, [])
        self.assertIsNone(total)

    def test_all_explicit_pagination_pages_are_returned(self):
        html = '''<div class="noticia"><h3><a href="/sxc/gl/informacion/tablon/2026/ANUNCIO_PROG_1.html">secretaria</a></h3>
        <p class="fecha">09/10/2026</p><p>Acta</p></div><p class="avisoNoticia">11 resultados atopados</p>
        <nav class="pagination"><a href="?page=1">1</a><a href="?page=2">2</a><a href="?page=3">3</a></nav>'''
        rows, pages, total = parse_listing(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(total, 11)
        self.assertEqual(pages, [BOARD + "?page=1", BOARD + "?page=2", BOARD + "?page=3"])

    def test_detail_keeps_expediente_and_attachment(self):
        html = '''<div class="col-md-9"><h2>Secretaría</h2><div>17/09/2026</div>
        <p>Convocatoria de empleo público</p><div class="article"><p>EXP: 2026/E001/000005</p>
        <a title="Bases.pdf" href="/sxc/export/sites/toques/recursos/downloads/Tablon/2026/bases.pdf">Bases</a></div></div>'''
        result = parse_detail(html, BOARD)
        self.assertEqual(result["fecha_publicacion"], "2026-09-17")
        self.assertEqual(result["expediente"], "2026/E001/000005")
        self.assertEqual(result["adjuntos"][0]["url"], "https://sede.toques.es/sxc/export/sites/toques/recursos/downloads/Tablon/2026/bases.pdf")


if __name__ == "__main__":
    unittest.main()
