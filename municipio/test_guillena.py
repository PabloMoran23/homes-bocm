import unittest

from municipio.adapters.guillena import GuillenaAyuntamientoAdapter, parse_wordpress_posts


def post(post_id, title, page):
    return {
        "id": post_id,
        "date": "2026-10-28T10:00:00",
        "link": f"https://guillena.org/notice-{post_id}/",
        "title": {"rendered": title},
        "content": {"rendered": '<p>Información municipal.</p><a href="https://guillena.org/wp-content/uploads/notice.pdf">PDF</a>'},
        "categories": [12],
        "_page": page,
    }


class FakeResponse:
    def __init__(self, data, total_pages):
        self.data = data
        self.headers = {"X-WP-TotalPages": str(total_pages)}

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.visited = []

    def get(self, url, params, timeout):
        page = params["page"]
        self.visited.append(page)
        if page == 1:
            return FakeResponse([post(1, "Anuncio listado provisional becas de transporte", 1)], 2)
        return FakeResponse([post(2, "Bando de fiestas locales", 2)], 2)


class GuillenaNoticeTests(unittest.TestCase):
    def test_notice_parser_keeps_non_urbanism_and_attachment(self):
        rows = parse_wordpress_posts([post(1, "Anuncio listado provisional becas de transporte", 1)])
        self.assertEqual(len(rows), 1)
        self.assertIn("becas de transporte", rows[0]["titulo"].lower())
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-28")
        self.assertEqual(rows[0]["categoria"], "Tablon")
        self.assertIn("https://guillena.org/wp-content/uploads/notice.pdf", rows[0]["adjuntos"])

    def test_category_reader_visits_every_page(self):
        adapter = GuillenaAyuntamientoAdapter("guillena")
        adapter.session = FakeSession()
        posts, pages, incomplete = adapter._category_posts(12)
        rows = parse_wordpress_posts(posts)
        self.assertEqual(adapter.session.visited, [1, 2])
        self.assertEqual(pages, 2)
        self.assertFalse(incomplete)
        self.assertEqual(len(rows), 2)
        self.assertTrue(any("fiestas" in row["titulo"].lower() for row in rows))


if __name__ == "__main__":
    unittest.main()
