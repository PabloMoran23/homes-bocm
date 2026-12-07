import unittest
from unittest.mock import patch

from municipio.adapters.sabero import SaberoAyuntamientoAdapter, parse_web_page, WEB_BOARD
from municipio.gestiona_board import BoardResult


class SaberoNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_and_explicit_date(self):
        html = '''<div class="par"><h3><a href="/_contenidos/tablon-de-anuncios/2026/bando.html">BANDO FIESTAS LOCALES</a></h3>
        <strong>Fecha de publicación: </strong>Tue Apr 29 00:00:00 CEST 2026<br></div>'''
        rows, _ = parse_web_page(html, WEB_BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO FIESTAS LOCALES")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-04-29")
        self.assertTrue(rows[0]["id"].startswith("sabero-web-"))

    def test_follows_all_official_pages_and_unions_sede(self):
        first = '''<div class="par"><h3><a href="/_contenidos/tablon-de-anuncios/2026/a.html">Aviso vecinal</a></h3></div>
        <a href="?page=2">2</a>'''
        second = '''<div class="par"><h3><a href="/_contenidos/tablon-de-anuncios/2025/b.html">Anuncio de empleo</a></h3></div>'''

        class Response:
            def __init__(self, text, url): self.text, self.url = text, url
            def raise_for_status(self): pass

        class Session:
            headers = {}
            def get(self, url, timeout):
                return Response(first if "page=" not in url else second, url)

        adapter = SaberoAyuntamientoAdapter("sabero")
        sede_row = {"id": "gestiona-stable", "titulo": "Subvención", "url": "https://sabero.sedelectronica.es/preview-document/123"}
        with patch("municipio.adapters.sabero.requests.Session", return_value=Session()), \
             patch("municipio.adapters.sabero.read_board", return_value=BoardResult("https://sabero.sedelectronica.es/board/", [sede_row], 0, False)):
            result = adapter.read_anuncios(WEB_BOARD)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual({r["titulo"] for r in result.anuncios}, {"Aviso vecinal", "Anuncio de empleo", "Subvención"})


if __name__ == "__main__":
    unittest.main()
