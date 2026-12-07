import unittest

from municipio.adapters.castilleja_de_guzman import _read_archive, parse_municipal_archive, parse_pgom_documents


class CastillejaDeGuzmanParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '''<div class="listado listado-anuncios"><div class="item">
          <span class="link">18/05/2026</span><h3><a href="/docs/empleo.pdf">Bolsa de empleo de administrativo</a></h3>
        </div></div><div class="pm-pager"></div>'''
        rows, next_url = parse_municipal_archive(page, "https://www.castillejadeguzman.es/lista/", "anuncio")
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bolsa de empleo de administrativo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-05-18")

    def test_archive_pagination_visits_every_advertised_page(self):
        first = '''<div class="listado-bandos"><div class="item"><h3><a href="/docs/one.pdf">Bando uno</a></h3></div>
          <div class="pm-pager"><a aria-label="Next" href="?page=2">Siguiente</a></div></div>'''
        second = '''<div class="listado-bandos"><div class="item"><h3><a href="/docs/two.pdf">Bando dos</a></h3></div>
          <div class="pm-pager"></div></div>'''
        pages = {
            "https://example.test/bandos/": first,
            "https://example.test/bandos/?page=2": second,
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        rows, clicks, truncated = _read_archive(fetch, "https://example.test/bandos/", "bando")
        self.assertEqual(len(rows), 2)
        self.assertEqual(clicks, 1)
        self.assertFalse(truncated)
        self.assertEqual(len(visited), 2)

    def test_pgom_document_inventory(self):
        rows = parse_pgom_documents(
            '<a href="/export/Galeria-de-Documentos-PGOM/avance.pdf">Documento de Avance</a>',
            "https://www.castillejadeguzman.es/es/temas/pgom/documentacion/",
        )
        self.assertEqual(rows[0]["titulo"], "Documento de Avance")
        self.assertTrue(rows[0]["url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
