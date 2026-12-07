import unittest

from municipio.adapters.aia import BOARD_URL, parse_notice_page, read_notice_board


def notice(title: str, token: str) -> str:
    return f'''<html><head><title>Tablón de anuncios - Aia</title></head>
    <body><div id="content"><p><a href="/documents/1653150/0/{token}.pdf/{token}">{title}</a></p></div></body></html>'''


class AiaNoticeBoardTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_keeps_source_metadata(self):
        html = notice("Convocatoria de ayudas municipales", "11111111-1111-4111-8111-111111111111")
        rows, next_page, is_board = parse_notice_page(html, BOARD_URL)
        self.assertTrue(is_board)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de ayudas municipales")
        self.assertEqual(rows[0]["categoria"], "Tablón de anuncios")
        self.assertTrue(rows[0]["url"].startswith("https://www.aia.eus/documents/"))
        self.assertEqual(rows[0]["fecha_publicacion"], None)

    def test_reads_and_deduplicates_multiple_pages(self):
        first_url = BOARD_URL
        second_url = BOARD_URL + "?page=2"
        first = notice("Anuncio de empleo", "11111111-1111-4111-8111-111111111111").replace(
            "</div>", f'<a rel="next" href="{second_url}">Siguiente</a></div>'
        )
        second = '''<html><head><title>Tablón de anuncios - Aia</title></head><body>
        <div id="content">
        <a href="/documents/1653150/0/a.pdf/11111111-1111-4111-8111-111111111111">Anuncio de empleo</a>
        <a href="/documents/1653150/0/b.pdf/22222222-2222-4222-8222-222222222222">Ordenanza fiscal</a>
        </div></body></html>'''
        pages = {first_url: first, second_url: second}
        result = read_notice_board(first_url, fetch=pages.__getitem__)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)


if __name__ == "__main__":
    unittest.main()
