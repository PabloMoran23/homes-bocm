import unittest
from unittest.mock import patch

from municipio.adapters.altorricon import parse_municipal_page, read_all
from municipio.gestiona_board import BoardResult


class AltorriconParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_published_date(self):
        html = '''<div class="card"><span class="card-body">martes, 3 marzo 2026
        <p class="mb-0"><a class="card-title" href="/-/asset_publisher/x/content/id/12345">BANDO SOBRE HORARIO DE FIESTAS</a></p></span></div>'''
        rows, next_page = parse_municipal_page(html, "https://www.xn--altorricn-d7a.es/tabl%C3%B3n-de-anuncios")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO SOBRE HORARIO DE FIESTAS")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-03")
        self.assertEqual(rows[0]["id"], "altorricon-liferay-12345")

    def test_archive_page_exposes_next_page_and_keeps_all_cards(self):
        html = '''<div class="card"><a class="card-title" href="/-/asset_publisher/x/content/id/123">Ayuda</a></div>
        <div class="card"><a class="card-title" href="/-/asset_publisher/x/content/id/124">Ordenanza</a></div>
        <a href="?page=2">Siguiente</a>'''
        rows, next_page = parse_municipal_page(html, "https://www.xn--altorricn-d7a.es/tabl%C3%B3n-de-anuncios")
        self.assertEqual([row["documento_id"] for row in rows], ["123", "124"])
        self.assertEqual(next_page, "https://www.xn--altorricn-d7a.es/tabl%C3%B3n-de-anuncios?page=2")

    def test_reader_visits_multiple_archive_pages(self):
        first = '''<div class="card"><a class="card-title" href="/-/asset_publisher/x/content/id/123">Ayuda</a></div>
        <a href="?page=2">Siguiente</a>'''
        second = '<div class="card"><a class="card-title" href="/-/asset_publisher/x/content/id/124">Bando</a></div>'
        calls = []

        class Response:
            status_code = 200
            url = ""
            def __init__(self, text, url): self.text, self.url = text, url
            def raise_for_status(self): pass

        def fetch(url, **kwargs):
            calls.append(url)
            return Response(first if len(calls) == 1 else second, url)

        class Session:
            headers = {}
            def get(self, url, **kwargs): return Response("<div class='journal-content-article'>Notice body</div>", url)

        with patch("municipio.adapters.altorricon.requests.Session", return_value=Session()):
            result = read_all("https://altorricon.sedelectronica.es/board/", fetch=fetch,
                              shared_reader=lambda url: BoardResult(url, [], 0, False))
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
