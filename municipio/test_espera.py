import unittest

from municipio.adapters.espera import parse_municipal_page, parse_sede_page


class EsperaParserTests(unittest.TestCase):
    def test_municipal_archive_pagination_is_followed(self):
        first = '''<div class="items-row"><h2><a href="/ayuntamiento/tablon-de-anuncios?catid=9&amp;id=10&amp;view=article">Convocatoria cultural</a></h2><time>08 Octubre 2026</time></div><a href="?start=10">2</a>'''
        second = '''<div class="items-row"><h2><a href="/ayuntamiento/tablon-de-anuncios?catid=9&amp;id=11&amp;view=article">Aprobación de ordenanza</a></h2><time>12 Noviembre 2026</time></div>'''
        rows1, next1 = parse_municipal_page(first, "https://www.espera.es/ayuntamiento/tablon-de-anuncios")
        rows2, next2 = parse_municipal_page(second, "https://www.espera.es/ayuntamiento/tablon-de-anuncios?start=10")
        self.assertEqual(len(rows1), 1)
        self.assertEqual(len(rows2), 1)
        self.assertIn("start=10", next1[0])
        self.assertEqual(rows1[0]["fecha_publicacion"], "2026-10-08")
        self.assertEqual(rows2[0]["fecha_publicacion"], "2026-11-12")
        self.assertNotEqual(rows1[0]["id"], rows2[0]["id"])

    def test_sede_captures_non_urbanism_notice_and_document_links(self):
        html = '''<table id="fila"><tbody><tr><td>2026-123456</td><td>03/04/2026</td><td>10/04/2026</td><td>Convocatoria de empleo público</td><td><a title="Descargar PDF" href="/edictos/edicto/descarga.action?codigo=2026-123456">PDF</a><a title="Ver" href="/edictos/edicto/publico.action?codigo=2026-123456">Ver</a></td></tr></tbody></table>'''
        rows = parse_sede_page(html, "https://sede.espera.es/edictos/publico?idOrgan=19")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-04-03")
        self.assertEqual(rows[0]["fecha_fin"], "2026-04-10")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://sede.espera.es/edictos/edicto/descarga.action?codigo=2026-123456")


if __name__ == "__main__":
    unittest.main()
