from __future__ import annotations

import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.flix import deduplicate_union, parse_etaluer_item, parse_wordpress_list, read_etaluer


class FlixAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_and_source_metadata(self):
        item = {
            "id_edicte": "12345",
            "titol": "Bases per a una plaça d'administratiu",
            "descripcio": "Convocatòria de personal municipal",
            "data_publicacio": "02/03/2026",
            "data_retirada": "16/03/2026",
            "tags": ["HISTORIC"],
        }
        detail = {
            "classificacions": [
                {"concepte": "Matèries", "categoria": "Personal", "subcategoria": None},
                {"concepte": "Procedència", "categoria": "General", "subcategoria": None},
            ],
            "documents": [{"uuidEdicte": "a1b2", "uuidDiligencia": "c3d4"}],
        }
        row = parse_etaluer_item(item, detail)
        self.assertEqual(row["id"], "etaluer-flix-12345")
        self.assertEqual(row["categoria"], "Personal")
        self.assertEqual(row["fecha_publicacion"], "2026-03-02")
        self.assertEqual(row["fecha_fin"], "2026-03-16")
        self.assertEqual(len(row["adjuntos"]), 2)
        self.assertTrue(row["url"].startswith("https://"))

    def test_reads_all_pages_and_does_not_filter_non_urbanism(self):
        first_page = {
            "totalEdictes": 2,
            "edictes": [{
                "id_edicte": "11", "titol": "Aprovació d'una ordenança fiscal",
                "descripcio": "Exposició pública", "data_publicacio": "2026-01-02",
                "data_retirada": None, "tags": [], "classificacions": [],
            }],
        }
        second_page = {
            "totalEdictes": 2,
            "edictes": [{
                "id_edicte": "12", "titol": "Llista provisional de persones admeses",
                "descripcio": "Procés selectiu municipal", "data_publicacio": "2026-01-03",
                "data_retirada": None, "tags": [], "classificacions": [],
            }],
        }
        calls = []

        def fetch_json(url):
            calls.append(url)
            parsed = urlparse(url)
            params = parse_qs(parsed.query)
            if parsed.path == "/api/edictes":
                return first_page if params["page"] == ["1"] else second_page
            if parsed.path.endswith("/11"):
                return {"id_edicte": "11", "documents": [], "adjunts": []}
            if parsed.path.endswith("/12"):
                return {"id_edicte": "12", "documents": [], "adjunts": []}
            self.fail(f"Unexpected source request {url}")

        result = read_etaluer(fetch_json=fetch_json, include_rss=False)
        self.assertEqual([row["documento_id"] for row in result.anuncios], ["11", "12"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertTrue(any("page=2" in url for url in calls))
        self.assertIn("Llista provisional de persones admeses", [row["titulo"] for row in result.anuncios])

    def test_marks_failed_detail_or_short_archive_as_truncated(self):
        page = {"totalEdictes": 2, "edictes": [{"id_edicte": "1", "titol": "Un anunci"}]}

        def fetch_json(url):
            parsed = urlparse(url)
            if parsed.path == "/api/edictes":
                return page if parse_qs(parsed.query)["page"] == ["1"] else {"totalEdictes": 2, "edictes": []}
            raise OSError("temporary detail failure")

        result = read_etaluer(fetch_json=fetch_json, include_rss=False)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)

    def test_wordpress_exposure_list_keeps_each_linked_notice(self):
        source = "https://www.flix.cat/ajuntament/informacio/exposicio-publica/"
        html = """
        <div class="post-content">
          <h4><a href="https://www.flix.cat/wp-content/uploads/notice.pdf">Llicència ambiental</a></h4>
          <h4><a href="https://www.flix.cat/wp-content/uploads/decret.pdf">Cessió d'un immoble</a></h4>
        </div>
        """
        rows = parse_wordpress_list(html, source, "Exposició pública")
        self.assertEqual(len(rows), 2)
        self.assertEqual({row["titulo"] for row in rows}, {"Llicència ambiental", "Cessió d'un immoble"})
        self.assertTrue(all(row["adjuntos"] for row in rows))

    def test_same_title_with_different_publication_dates_are_distinct_notices(self):
        notices = [
            {"id": "etaluer-flix-archive", "documento_id": "archive", "titulo": "Aprovació inicial d'ordenança", "fecha_publicacion": "2026-07-06", "url": "https://example.test/1"},
            {"id": "etaluer-flix-current", "documento_id": "current", "titulo": "Aprovació inicial d'ordenança", "fecha_publicacion": "2026-11-26", "url": "https://example.test/2"},
        ]
        self.assertEqual(len(deduplicate_union(notices)), 2)


if __name__ == "__main__":
    unittest.main()
