import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.chozas_de_abajo import _post_record, read_wordpress_archive


class ChozasDeAbajoArchiveTests(unittest.TestCase):
    def test_paginates_and_keeps_non_urbanism_notice_and_source_metadata(self):
        calls = []

        def fake_fetch(url):
            calls.append(url)
            parsed = urlparse(url)
            if parsed.path.endswith("/categories"):
                return ([{"id": 57, "slug": "tablon-de-anuncios", "name": "Tablón de Anuncios"}], {})
            query = parse_qs(parsed.query)
            page = int(query["page"][0])
            headers = {"x-wp-totalpages": "2", "x-wp-total": "2"}
            record = {
                "id": page,
                "date_gmt": f"2026-10-0{page}T10:00:00",
                "link": f"https://www.chozasdeabajo.com/notice-{page}/",
                "title": {"rendered": "XXI Feria de la Patata" if page == 1 else "Convocatoria de empleo"},
                "excerpt": {"rendered": "<p>Municipal notice</p>"},
                "content": {"rendered": '<p>Todos los vecinos invitados.</p><a href="/wp-content/uploads/cartel.pdf">Cartel</a>'},
                "_embedded": {"wp:term": [[{"taxonomy": "category", "name": "Tablón de Anuncios"}]]},
            }
            return ([record], headers)

        rows, pages, truncated = read_wordpress_archive(fetch_json=fake_fetch)
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["titulo"], "XXI Feria de la Patata")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-01")
        self.assertEqual(rows[0]["categoria"], "Tablón de Anuncios")
        self.assertEqual(rows[0]["adjuntos"], ["https://www.chozasdeabajo.com/wp-content/uploads/cartel.pdf"])
        self.assertTrue(rows[0]["id"].startswith("chozas-wp-"))
        self.assertEqual(len(calls), 3)  # category discovery and both list pages

    def test_missing_date_stays_empty(self):
        rec = _post_record({"id": 9, "title": {"rendered": "Notice"}, "content": {"rendered": ""}, "link": "https://www.chozasdeabajo.com/n/"})
        self.assertIsNone(rec["fecha_publicacion"])


if __name__ == "__main__":
    unittest.main()
