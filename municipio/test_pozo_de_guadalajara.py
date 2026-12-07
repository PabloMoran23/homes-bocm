import unittest

from municipio.adapters.pozo_de_guadalajara import parse_archive_page


class PozoArchiveTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_attachment(self):
        html = '''<section class="tablon"><ul><li class="tablon__anuncio">
          <h3 class="tablon__titulo"><a href="https://pozodeguadalajara.com/tablon/bando-fiestas/">Bando de fiestas</a></h3>
          <p class="tablon__fechas"><time datetime="2026-03-04T10:00:00+01:00">4 de marzo</time></p>
          <p><a href="/descargas/tablon/4/bando.pdf">Bando PDF</a></p>
        </li></ul></section>'''
        rows, next_page = parse_archive_page(html, "https://pozodeguadalajara.com/tablon-de-anuncios/")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bando de fiestas")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://pozodeguadalajara.com/descargas/tablon/4/bando.pdf")

    def test_follows_archive_pagination(self):
        first = '''<ul><li class="tablon__anuncio"><h3 class="tablon__titulo"><a href="/tablon/a/">Aviso A</a></h3></li></ul>
        <nav class="pagination"><a href="/tablon-de-anuncios/page/2/" rel="next">Siguiente</a></nav>'''
        second = '''<ul><li class="tablon__anuncio"><h3 class="tablon__titulo"><a href="/tablon/b/">Aviso B</a></h3></li></ul>'''
        rows1, next_page = parse_archive_page(first, "https://pozodeguadalajara.com/tablon-de-anuncios/")
        rows2, no_next = parse_archive_page(second, next_page)
        self.assertEqual(next_page, "https://pozodeguadalajara.com/tablon-de-anuncios/page/2/")
        self.assertEqual([r["titulo"] for r in rows1 + rows2], ["Aviso A", "Aviso B"])
        self.assertIsNone(no_next)


if __name__ == "__main__":
    unittest.main()
