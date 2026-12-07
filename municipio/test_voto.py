import unittest

from municipio.adapters.voto import parse_planning_posts, parse_wp_posts, read_wordpress_archive


def post(post_id, title, date, category, content=""):
    return {
        "id": post_id,
        "date": date,
        "link": f"https://ayuntamiento-voto.com/aviso-{post_id}/",
        "title": {"rendered": title},
        "excerpt": {"rendered": "<p>Texto breve</p>"},
        "content": {"rendered": content},
        "_embedded": {"wp:term": [[{"taxonomy": "category", "name": category}]]},
    }


class VotoAnnouncementTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        records = parse_wp_posts([
            post(73, "Convocatoria de empleo municipal", "2025-03-04T10:00:00", "Tablón de anuncios",
                 "<p>Proceso selectivo de personal de limpieza.</p><a href='https://ayuntamiento-voto.com/files/bases.pdf'>Bases</a>"),
        ])
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["id"], "voto-wp-73")
        self.assertEqual(records[0]["fecha_publicacion"], "2025-03-04")
        self.assertIn("Proceso selectivo", records[0]["descripcion"])
        self.assertEqual(records[0]["adjuntos"], [{"url": "https://ayuntamiento-voto.com/files/bases.pdf", "titulo": "Bases"}])

    def test_reads_all_reported_pages(self):
        requested = []

        def fake_fetch(url):
            requested.append(url)
            if "page=1&" in url:
                return [post(1, "Bando", "2024-01-03T00:00:00", "Tablón de anuncios")], 2
            if "page=2&" in url:
                return [post(2, "Subvención", "2024-02-05T00:00:00", "Tablón de anuncios")], 2
            self.fail(f"Unexpected page URL: {url}")

        result = read_wordpress_archive(fetch_json=fake_fetch)
        self.assertEqual(len(requested), 2)
        self.assertEqual({row["id"] for row in result.anuncios}, {"voto-wp-1", "voto-wp-2"})
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_planning_documents_are_separate_from_notices(self):
        rows = parse_planning_posts([
            post(866, "Modificación puntual NNSS", "2023-02-07T17:04:40", "Normativa",
                 "<a href='https://ayuntamiento-voto.com/files/plan.pdf'>Documento aprobado</a>"),
        ])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "voto-proy-wp-866")
        self.assertEqual(rows[0]["fecha_publicacion"], "2023-02-07")
        self.assertEqual(rows[0]["documentos"][0]["url"], "https://ayuntamiento-voto.com/files/plan.pdf")
        self.assertIsNone(rows[0]["geometry"])

    def test_repeated_archive_page_is_truncated(self):
        repeated = [post(1, "Bando", "2024-01-03T00:00:00", "Tablón de anuncios")]
        result = read_wordpress_archive(fetch_json=lambda _url: (repeated, 2))
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
