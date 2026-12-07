import unittest
from unittest.mock import patch

from municipio.gestiona_board import BoardResult
from municipio.adapters.ariany import ArianyAyuntamientoAdapter, parse_archive_page


class ArianyAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        html = '''<div class="advertisements-results"><div>
          <a href="/ca/anuncis/permis-autotaxi">Anunci Permís municipal Autotaxi Ariany
          <span>09/10/2026</span></a></div></div>'''
        rows, next_url = parse_archive_page(html, "https://ajariany.net/ca/anuncis")
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        self.assertIn("Autotaxi", rows[0]["titulo"])
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-09")

    def test_reader_visits_every_archive_page_and_unions_board(self):
        first = '''<div class="advertisements-results"><a href="/ca/anuncis/a">Convocatòria de feina 1/2/2026</a></div>
          <ul class="pager"><li class="pager__item--next"><a href="?page=1">Next</a></li></ul>'''
        second = '''<div class="advertisements-results"><a href="/ca/anuncis/b">Ordenança 2/2/2026</a></div>'''
        detail = '<main><div>Data de publicació 01/02/2026</div></main>'

        class Response:
            def __init__(self, url, text): self.url, self.text = url, text
            def raise_for_status(self): pass

        class Session:
            headers = {}
            calls = []
            def get(self, url, timeout):
                self.calls.append(url)
                if "?page=1" in url: return Response(url, second)
                if "/ca/anuncis/a" in url or "/ca/anuncis/b" in url: return Response(url, detail)
                return Response(url, first)

        session = Session()
        board_result = BoardResult("https://ajariany.sedelectronica.es/board/", [
            {"id": "board-1", "titulo": "Notice from board"}], 0, False)
        with patch("municipio.adapters.ariany.read_board", return_value=board_result), \
             patch("municipio.adapters.ariany.requests.Session", return_value=session):
            result = ArianyAyuntamientoAdapter("ariany").read_anuncios(board_result.board_url)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertTrue(any("?page=1" in url for url in session.calls))


if __name__ == "__main__":
    unittest.main()
