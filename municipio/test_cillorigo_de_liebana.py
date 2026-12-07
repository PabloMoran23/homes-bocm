import unittest

from municipio.adapters.cillorigo_de_liebana import parse_wordpress_posts, read_wordpress_archive


def post(post_id, title, date, category, content=""):
    return {
        "id": post_id,
        "date": date,
        "link": f"https://ayuntamientocillorigo.org/aviso-{post_id}/",
        "title": {"rendered": title},
        "excerpt": {"rendered": "<p>Texto público</p>"},
        "content": {"rendered": content},
        "_embedded": {"wp:term": [[{"taxonomy": "category", "name": category}]]},
    }


class CillorigoNoticeAdapterTests(unittest.TestCase):
    def test_captures_non_urbanism_employment_notice_and_document_metadata(self):
        parsed = parse_wordpress_posts([
            post(
                72,
                "Bases para proceso selectivo municipal",
                "2026-06-18T10:30:00",
                "Empleo y Subvenciones",
                '<p>Expediente número PEX/2025/017</p><a href="/wp-content/uploads/bases.pdf">Bases</a>',
            )
        ])
        self.assertEqual(len(parsed), 1)
        row = parsed[0]
        self.assertEqual(row["id"], "cillorigo-web-72")
        self.assertEqual(row["fecha_publicacion"], "2026-06-18")
        self.assertEqual(row["categoria"], "Empleo y Subvenciones")
        self.assertEqual(row["expediente"], "PEX/2025/017")
        self.assertEqual(row["adjuntos"][0]["url"], "https://ayuntamientocillorigo.org/wp-content/uploads/bases.pdf")

    def test_reads_all_archive_pages_and_deduplicates_stable_ids(self):
        pages = {
            1: ([post(10, "Bando", "2026-01-02T00:00:00", "Bandos")], 2),
            2: ([post(11, "Bases", "2026-01-03T00:00:00", "Empleo"),
                 post(10, "Bando", "2026-01-02T00:00:00", "Bandos")], 2),
        }
        visited = []

        def fetch(page_number):
            visited.append(page_number)
            return pages[page_number]

        rows, pages_visited, truncated = read_wordpress_archive(fetch)
        self.assertEqual(visited, [1, 2])
        self.assertEqual(pages_visited, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["id"] for row in rows], ["cillorigo-web-10", "cillorigo-web-11"])

    def test_marks_failed_later_page_as_truncated_and_keeps_first_page(self):
        def fetch(page_number):
            if page_number == 1:
                return [post(10, "Aviso", "2026-01-02T00:00:00", "Avisos")], 2
            raise OSError("archive unavailable")

        rows, pages_visited, truncated = read_wordpress_archive(fetch)
        self.assertEqual(len(rows), 1)
        self.assertEqual(pages_visited, 1)
        self.assertTrue(truncated)


if __name__ == "__main__":
    unittest.main()
