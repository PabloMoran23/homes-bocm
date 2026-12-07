import unittest
from urllib.request import Request

from municipio.adapters.iznalloz import IznallozAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento original</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">{date}</td>
      <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class GestionaReaderTests(unittest.TestCase):
    def test_discovers_sitemap_category_lists(self):
        sitemap = '''<a href="/board/">Tablón</a>
          <a href="/board/975040b6-f59b-11de-b600-00237da12c6a">Anuncios</a>
          <a href="https://example.invalid/board/other">External</a>'''
        urls = IznallozAyuntamientoAdapter.discover_board_urls(sitemap)
        self.assertEqual(len(urls), 2)
        self.assertIn("https://iznalloz.sedelectronica.es/board/", urls)
        self.assertIn("https://iznalloz.sedelectronica.es/board/975040b6-f59b-11de-b600-00237da12c6a", urls)

    def test_non_urbanism_notice_is_preserved(self):
        html = '<table>' + _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de Junta de Gobierno Local",
            "Órganos de gobierno",
            "01/12/2026",
        ) + '</table>'
        from municipio.gestiona_board import parse_rows

        rows = parse_rows(html, "https://iznalloz.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Órganos de gobierno")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_reader_follows_additional_page(self):
        doc1 = "11111111-1111-4111-8111-111111111111"
        doc2 = "22222222-2222-4222-8222-222222222222"
        first = '<table>' + _row(doc1, "Aprobación presupuestaria", "Anuncios", "01/12/2026") + '</table>'
        first += '''<a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = '<table>' + _row(doc2, "Convocatoria de empleo", "Empleo", "02/12/2026") + '</table>'
        responses = iter([first, second])
        seen = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return next(responses)

        result = read_board(
            "https://iznalloz.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(seen, [
            "https://iznalloz.sedelectronica.es/board/",
            "https://iznalloz.sedelectronica.es/next",
        ])


if __name__ == "__main__":
    unittest.main()
