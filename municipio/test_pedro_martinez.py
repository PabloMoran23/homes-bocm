import unittest
from unittest.mock import patch

from municipio.adapters.pedro_martinez import (
    ARCHIVE_URL,
    PedroMartinezAyuntamientoAdapter,
    parse_archive_page,
)
from municipio.gestiona_board import BoardResult


class PedroMartinezArchiveTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_documented_date(self):
        page = '''<div class="item"><h3>LISTADO CANDIDATOS JURADO</h3>
          <span class="fecha">13 febrero 2023</span>
          <a href="/participacion/anuncios/LISTADO-CANDIDATOS-JURADO/">Ir al detalle</a></div>'''
        rows, next_page = parse_archive_page(ARCHIVE_URL, page)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "LISTADO CANDIDATOS JURADO")
        self.assertEqual(rows[0]["fecha_publicacion"], "2023-02-13")
        self.assertIn("/participacion/anuncios/LISTADO-CANDIDATOS-JURADO/", rows[0]["url"])

    def test_archive_pagination_is_followed_and_union_deduplicated(self):
        first = '''<div class="item"><h3>Subvención</h3><span class="fecha">6 junio 2024</span>
          <a href="/participacion/anuncios/subvencion/">Ir al detalle</a></div>
          <a class="next" href="?page=2">Siguiente</a>'''
        second = '''<div class="item"><h3>Ordenanza</h3><span class="fecha">9 enero 2024</span>
          <a href="/participacion/anuncios/ordenanza/">Ir al detalle</a></div>'''

        class FakeAdapter(PedroMartinezAyuntamientoAdapter):
            def _fetch(self, url):
                if "page=2" in url:
                    return type("Response", (), {"text": second, "url": url})()
                if url == ARCHIVE_URL:
                    return type("Response", (), {"text": first, "url": url})()
                return type("Response", (), {"text": "<main><p>Texto oficial</p></main>", "url": url})()

        board = BoardResult("https://pedromartinez.sedelectronica.es/board/", [], 0, False)
        with patch("municipio.adapters.pedro_martinez.read_board", return_value=board):
            rows = FakeAdapter("pedro-martinez").read_anuncios(board.board_url)
        self.assertEqual({row["titulo"] for row in rows.anuncios}, {"Subvención", "Ordenanza"})
        self.assertFalse(rows.truncated)
        self.assertEqual(rows.clicks, 1)

    def test_shared_board_records_are_preserved(self):
        board_row = {"id": "gestiona-unique", "titulo": "Aprobación definitiva del plan", "url": "https://pedromartinez.sedelectronica.es/preview-document/1"}
        board = BoardResult("https://pedromartinez.sedelectronica.es/board/", [board_row], 2, False)

        class FakeAdapter(PedroMartinezAyuntamientoAdapter):
            def _fetch(self, url):
                return type("Response", (), {"text": "<html></html>", "url": url})()

        with patch("municipio.adapters.pedro_martinez.read_board", return_value=board):
            result = FakeAdapter("pedro-martinez").read_anuncios(board.board_url)
        self.assertEqual(result.anuncios[0], board_row)
        self.assertEqual(result.clicks, 2)


if __name__ == "__main__":
    unittest.main()
