from __future__ import annotations

import unittest

from municipio.adapters.polan import PolanAyuntamientoAdapter, read_archive


class PolanAdapterTests(unittest.TestCase):
    def test_archive_walks_multiple_pages_and_keeps_non_urbanism_notice(self):
        first = """
        <html><body><div class="item">
          <h2><a href="/ayuntamiento/tablon-de-anuncios/501-bolsa-empleo">Convocatoria bolsa de empleo</a></h2>
          <dd class="published">04 Abril 2024</dd><p>Bases para selección de personal.</p>
          <a href="/images/documentos/bases.pdf">Bases</a>
        </div><ul class="pagination"><li class="pagination-next"><a href="?start=20">Siguiente</a></li></ul></body></html>
        """
        second = """
        <html><body><div class="item">
          <h2><a href="/ayuntamiento/tablon-de-anuncios/502-ordenanza">Aprobación inicial de ordenanza</a></h2>
          <dd class="published">12 Mayo 2024</dd><p>Exposición pública de la norma.</p>
        </div></body></html>
        """
        visited = []

        def fetch(url):
            visited.append(url)
            return first if "start=" not in url else second

        result = read_archive(fetch)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(sum("start=" in url for url in visited), 1)
        self.assertEqual(len(visited), 4)  # two listing pages plus both article pages
        employment = next(row for row in result.anuncios if "empleo" in row["titulo"].lower())
        self.assertEqual(employment["fecha_publicacion"], "2024-04-04")
        self.assertEqual(employment["adjuntos"][0]["url"], "https://aytopolan.es/images/documentos/bases.pdf")
        self.assertTrue(employment["id"].startswith("polan-ayto-"))

    def test_failure_after_first_archive_page_marks_union_truncated(self):
        document = '<div class="item"><h2><a href="/ayuntamiento/tablon-de-anuncios/1-aviso">Aviso general</a></h2></div><a class="pagination-next" href="?start=20">Siguiente</a>'

        def fetch(url):
            if "start=" in url:
                raise OSError("archive unavailable")
            return document

        result = read_archive(fetch)
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)

    def test_planning_record_uses_verified_date_and_document(self):
        row = PolanAyuntamientoAdapter.planning_records()[0]
        self.assertEqual(row["codigo_ine"], "45133")
        self.assertEqual(row["fecha_acuerdo"], "2019-02-13")
        self.assertIn("expte_001_19_pl_polan.pdf", row["url_documento"])
        self.assertIsNone(row["fecha"])


if __name__ == "__main__":
    unittest.main()
