import unittest
from unittest.mock import patch

from municipio.adapters.valdaliga import ENTRY_URL, ValdaligaAyuntamientoAdapter, parse_page


class ValdaligaBoardTests(unittest.TestCase):
    def test_non_urban_notice_and_documented_date(self):
        body = '''<table><tr><th>Título</th></tr>
          <tr><td>04/02/2025 09:00:00</td><td>Convocatoria de empleo público</td><td>Alcaldía</td><td>Empleo</td></tr></table>'''
        rows, next_page = parse_page(body, "https://publica.example/listado")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-02-04")
        self.assertEqual(rows[0]["url"], "https://publica.example/listado")

    def test_reads_all_exposed_pages_and_deduplicates(self):
        adapter = ValdaligaAyuntamientoAdapter("valdaliga")
        page1 = '''<a href="/listado?page=1">Tablón</a><table>
          <tr><td>Bando municipal</td><td>2025-03-01</td></tr></table>
          <a rel="next" href="/listado?page=2">Siguiente</a>'''
        page2 = '''<table><tr><td>Subvenciones culturales</td><td>02/03/2025</td></tr>
          <tr><td>Bando municipal</td><td>2025-03-01</td></tr></table>'''
        fetched = {ENTRY_URL: f'<a href="/externos?enlacePortada=tablon">Tablón</a>',
                   "https://sedevaldaliga.simplificacloud.com/externos?enlacePortada=tablon": page1,
                   "https://sedevaldaliga.simplificacloud.com/listado?page=2": page2}
        with patch.object(adapter, "_fetch", side_effect=lambda url, opener: (fetched.get(url, "<html></html>"), url)):
            result = adapter.read_anuncios(ENTRY_URL)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bando municipal", "Subvenciones culturales"})
        self.assertEqual(len(result.anuncios), 2)


if __name__ == "__main__":
    unittest.main()
