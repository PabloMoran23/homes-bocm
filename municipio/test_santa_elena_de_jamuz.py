import unittest
from unittest.mock import patch

from municipio.adapters.santa_elena_de_jamuz import (
    ARCHIVE_URL, SantaElenaDeJamuzAdapter, parse_archive_page,
)
from municipio.gestiona_board import BoardResult


CARD = '''<li class="filter-all filter-bandos" data-date="1796428800"><div class="esg-media-cover-wrapper"><a href="/bando-limpieza/"><h2 class="esg-entry-title">BANDO LIMPIEZA DEL CAUCE</h2></a><div class="eg-tilted-blog-single-element-9">Aviso municipal.</div></div></li>'''


class Response:
    def __init__(self, text, url, status_code=200):
        self.text, self.url, self.status_code = text, url, status_code
    def raise_for_status(self):
        return None


class SantaElenaAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        rows = parse_archive_page(CARD, ARCHIVE_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO LIMPIEZA DEL CAUCE")
        self.assertEqual(rows[0]["categoria"], "bandos")
        self.assertEqual(rows[0]["descripcion"], "Aviso municipal.")
        self.assertIsNotNone(rows[0]["fecha_publicacion"])

    def test_archive_pagination_is_walked_and_union_deduplicated(self):
        adapter = SantaElenaDeJamuzAdapter()
        pages = {
            ARCHIVE_URL: CARD,
            ARCHIVE_URL + "page/2/": CARD.replace("/bando-limpieza/", "/empleo-publico/").replace("BANDO LIMPIEZA DEL CAUCE", "CONVOCATORIA EMPLEO")
        }
        def fake_get(url, **kwargs):
            return Response(pages[url], url) if url in pages else Response("", url, 404)
        adapter._get = fake_get
        board = BoardResult("https://example.test/board/", [{"id": "notice-1", "titulo": "Bando desde Gestiona"}], 0, False)
        with patch("municipio.adapters.santa_elena_de_jamuz.read_board", return_value=board):
            result = adapter.read_anuncios(board.board_url)
        self.assertEqual(len(result.anuncios), 3)
        self.assertFalse(result.truncated)
        self.assertEqual(adapter.last_capture["archive_pages"], 3)


if __name__ == "__main__":
    unittest.main()
