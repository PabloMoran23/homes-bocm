import unittest

from municipio.adapters.sarreaus import fetch_wp_posts, parse_wp_post


def post(post_id, title, category, url=None):
    return {
        "id": post_id,
        "date": "2026-03-14T10:00:00",
        "link": url or f"https://concellosarreaus.com/publicacion-{post_id}/",
        "title": {"rendered": title},
        "excerpt": {"rendered": "<p>Texto oficial</p>"},
        "content": {"rendered": '<p>Detalle <a href="/wp-content/uploads/documento.pdf">Bases</a></p>'},
        "_embedded": {"wp:term": [[{"name": category}]]},
    }


class SarreausParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_category_dates_and_attachment(self):
        row = parse_wp_post(post(42, "Convocatoria de subvención", "Subvencións"))
        self.assertIsNotNone(row)
        self.assertEqual(row["id"], "sarreaus-wp-42")
        self.assertEqual(row["categoria"], "Subvencións")
        self.assertEqual(row["fecha_publicacion"], "2026-03-14")
        self.assertEqual(row["adjuntos"][0]["url"], "https://concellosarreaus.com/wp-content/uploads/documento.pdf")

    def test_archive_pagination_reads_and_deduplicates_both_pages(self):
        calls = []
        pages = {
            1: ([post(1, "Bando", "Bandos"), post(2, "Subvención", "Subvencións")], 2),
            2: ([post(2, "Subvención", "Subvencións"), post(3, "Acta", "Novas e noticias")], 2),
        }

        def fake_fetch(page):
            calls.append(page)
            return pages[page]

        rows, visited, truncated = fetch_wp_posts(fake_fetch)
        self.assertEqual(calls, [1, 2])
        self.assertEqual(visited, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["id"] for row in rows], ["sarreaus-wp-1", "sarreaus-wp-2", "sarreaus-wp-3"])

    def test_failed_later_page_marks_partial_archive(self):
        def fake_fetch(page):
            if page == 1:
                return [post(1, "Bando", "Bandos")], 2
            raise OSError("temporary network failure")

        rows, visited, truncated = fetch_wp_posts(fake_fetch)
        self.assertEqual(len(rows), 1)
        self.assertEqual(visited, 1)
        self.assertTrue(truncated)


if __name__ == "__main__":
    unittest.main()
