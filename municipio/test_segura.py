import unittest

from municipio.adapters.segura import parse_index, parse_notice


class SeguraParserTest(unittest.TestCase):
    def test_non_urbanism_employment_notice_and_explicit_date(self):
        html = """
        <html><body><h1>Peoi baten kontratazioa - 2022-09-21</h1>
        <div class="content"><p>Segurako Udalaren iragarkia. Hautaketa prozesua.</p>
        <a href="/files/pages/2022/notice.pdf">Iragarkia.pdf</a></div></body></html>
        """
        row = parse_notice(html, "https://www.segura.eus/eu/orria/peoi-baten-kontratazioa")
        self.assertIn("kontratazioa", row["titulo"].lower())
        self.assertEqual(row["categoria"], "Lan eskaintza orokorra")
        self.assertEqual(row["fecha_publicacion"], "2022-09-21")
        self.assertEqual(row["adjuntos"][0]["url"], "https://www.segura.eus/files/pages/2022/notice.pdf")
        self.assertTrue(row["id"].startswith("segura-notice-"))

    def test_index_pagination_and_deduplication(self):
        page_one = """
        <ul><li><a href="/eu/orria/segurako-udalaren-iragarkia-2022-05-23">Segurako Udalaren iragarkia - 2022-05-23</a></li></ul>
        <a rel="next" href="?page=2">Siguiente</a>
        """
        rows_one, next_url = parse_index(page_one, "https://www.segura.eus/eu/atala/lan-eskaintzak")
        self.assertEqual(len(rows_one), 1)
        self.assertEqual(next_url, "https://www.segura.eus/eu/atala/lan-eskaintzak?page=2")
        page_two = """
        <ul>
          <li><a href="/eu/orria/segurako-udalaren-iragarkia-2022-05-23">Segurako Udalaren iragarkia - 2022-05-23</a></li>
          <li><a href="/eu/orria/peoi-baten-kontratazioa-2022-09-21">Peoi baten kontratazioa - 2022-09-21</a></li>
        </ul>
        """
        rows_two, next_two = parse_index(page_two, next_url)
        merged = {row["url"]: row for row in rows_one + rows_two}
        self.assertEqual(len(merged), 2)
        self.assertIsNone(next_two)
        self.assertIn("peoi-baten-kontratazioa", " ".join(merged))


if __name__ == "__main__":
    unittest.main()
