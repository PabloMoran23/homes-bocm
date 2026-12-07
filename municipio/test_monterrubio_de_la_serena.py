import unittest

from municipio.adapters.monterrubio_de_la_serena import (
    parse_atom_feed,
    parse_bop_page,
    parse_municipal_page,
)


class MonterrubioNoticeParserTests(unittest.TestCase):
    def test_captures_non_urbanism_notice_without_category_filter(self):
        page = '''<html><body><main>
        <a href="ver.php?pag=425">17-10-2025 . SUBVENCIÓN PARA INSTALACIÓN SOLAR FOTOVOLTAICA</a>
        <a href="ver.php?pag=426">17-09-2025 . SUBVENCIÓN PARA EDIFICIO PISOS TUTELADOS</a>
        </main></body></html>'''
        rows, _ = parse_municipal_page(page)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-10-17")
        self.assertEqual(rows[0]["titulo"], "SUBVENCIÓN PARA INSTALACIÓN SOLAR FOTOVOLTAICA")
        self.assertEqual(rows[0]["url"], "https://monterrubiodelaserena.es/ver.php?pag=425")
        self.assertTrue(rows[0]["id"].startswith("monterrubio-web-tablon-"))

    def test_discovers_all_archive_pagination_links(self):
        page = '''<html><body>
        <a href="ver.php?pag=416">04-03-2024. CITACIÓN MESA DE CONTRATACIÓN</a>
        <a href="tablon.php?ini=0">Primera</a><a href="tablon.php?ini=20">Siguientes</a>
        <a href="tablon.php?ini=72&amp;pag=9">Última [Pág 9]</a>
        </body></html>'''
        rows, pages = parse_municipal_page(page, "https://monterrubiodelaserena.es/tablon.php?ini=10")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-03-04")
        self.assertIn("https://monterrubiodelaserena.es/tablon.php?ini=72&pag=9", pages)

    def test_bop_list_uses_document_id_and_publication_date(self):
        page = '''<a href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=165444&amp;FechaSolicitada=202611260000">
        [4692/2026] Aprobación inicial del presupuesto general 2027</a>'''
        rows = parse_bop_page(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["documento_id"], "4692/2026")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-26")
        self.assertEqual(rows[0]["titulo"], "Aprobación inicial del presupuesto general 2027")

    def test_atom_feed_preserves_description_and_attachment(self):
        feed = '''<feed xmlns="http://www.w3.org/2005/Atom">
          <entry><title>Aviso general</title><id>tag:dip-badajoz.es,2025-10-17:425</id>
            <link rel="alternate" href="https://monterrubiodelaserena.es/ver_txt.php?pag=425" />
            <content type="html"><![CDATA[<p>Texto publicado</p><a href="/docs/aviso.pdf">Descargar</a>]]></content>
          </entry>
        </feed>'''
        rows = parse_atom_feed(feed)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-10-17")
        self.assertEqual(rows[0]["descripcion"], "Texto publicado Descargar")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://monterrubiodelaserena.es/docs/aviso.pdf")


if __name__ == "__main__":
    unittest.main()
