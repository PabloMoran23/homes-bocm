import unittest

from municipio.adapters.vilasantar import VilasantarAyuntamientoAdapter, parse_list_page


class VilasantarParserTests(unittest.TestCase):
    def test_extracts_non_urbanism_notice_without_filtering(self):
        page = '''<p class="avisoNoticia">Amósanse os 100 anuncios máis recentes</p>
        <div class="noticia top40"><h3><a href="/sxc/gl/informacion/tablon/2026/notice.html">EMPREGO</a></h3>
        <p class="fecha">19/06/2026</p><p>Decreto de nomeamento dun peón</p></div>'''
        rows, _, capped = parse_list_page(page, "https://sede.vilasantar.gal/sxc/gl/informacion/")
        self.assertTrue(capped)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "EMPREGO")
        self.assertEqual(rows[0]["titulo"], "Decreto de nomeamento dun peón")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-06-19")

    def test_reader_visits_all_pages_and_deduplicates(self):
        base = "https://sede.vilasantar.gal/sxc/gl/informacion/"
        pages = {
            base: '''<div class="noticia top40"><h3><a href="/one.html">CULTURA</a></h3><p class="fecha">01/02/2025</p><p>Axudas culturais</p></div>
              <a class="page-link" href="?page=2">2</a>''',
            base + "?page=2": '''<div class="noticia top40"><h3><a href="/two.html">EMPREGO</a></h3><p class="fecha">02/02/2025</p><p>Convocatoria de emprego</p></div>''',
            "https://sede.vilasantar.gal/one.html": "<div class='article'><p>Descrición</p><a href='/sxc/export/sites/vilasantar/recursos/downloads/Tablon/one.pdf'>PDF</a></div>",
            "https://sede.vilasantar.gal/two.html": "<div class='article'><p>Descrición</p></div>",
        }
        calls = []
        def fetch(url):
            calls.append(url)
            return pages[url]
        result = VilasantarAyuntamientoAdapter("vilasantar", {"fetch": fetch}).read_anuncios(base)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("https://sede.vilasantar.gal/sxc/export/sites/vilasantar/recursos/downloads/Tablon/one.pdf", result.anuncios[0]["adjuntos"])
        self.assertIn(base + "?page=2", calls)


if __name__ == "__main__":
    unittest.main()
