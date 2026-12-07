import unittest

from municipio.adapters.friol import read_html_pages


def _page(title, category, next_href=""):
    next_link = f'<a rel="next" href="{next_href}">Seguinte</a>' if next_href else ""
    return f"""<html><body>
      <table class="AdvertisementBoardListPanel"><tbody><tr>
        <td class="class_name"><a href="/preview-document/{title}">{title}</a></td>
        <td class="class_folderCode">EXP-1</td>
        <td class="class_folderName">Procedemento</td>
        <td class="class_boardCategory">{category}</td>
        <td class="class_description">Descrición orixinal</td>
        <td class="class_dateFrom">02/12/2026</td>
      </tr></tbody></table>{next_link}
    </body></html>"""


class FriolAdapterTests(unittest.TestCase):
    def test_reads_non_urbanism_notices_across_all_pages(self):
        pages = {
            "https://example.test/board/": _page("Convocatoria de emprego", "Emprego Público", "?page=2"),
            "https://example.test/board/?page=2": _page("Axudas para asociacións", "Subvencións"),
        }
        rows, visited, truncated = read_html_pages(
            "https://example.test/board/", pages.__getitem__, source="friol-test"
        )

        self.assertEqual(visited, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["titulo"] for row in rows], ["Convocatoria de emprego", "Axudas para asociacións"])
        self.assertEqual(rows[1]["categoria"], "Subvencións")
        self.assertEqual(rows[1]["fecha_publicacion"], "2026-12-02")

    def test_marks_failed_or_capped_pagination_as_truncated(self):
        rows, visited, truncated = read_html_pages(
            "https://example.test/board/",
            lambda url: _page("Emprego", "Emprego Público", "?page=2"),
            max_pages=1,
        )
        self.assertEqual(visited, 1)
        self.assertTrue(truncated)
        self.assertEqual(len(rows), 1)

    def test_does_not_assume_an_unexplained_empty_archive_is_complete(self):
        rows, visited, truncated = read_html_pages(
            "https://example.test/board/", lambda url: "<html><body></body></html>"
        )
        self.assertEqual(rows, [])
        self.assertEqual(visited, 1)
        self.assertTrue(truncated)


if __name__ == "__main__":
    unittest.main()
