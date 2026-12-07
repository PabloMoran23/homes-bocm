import unittest
from unittest.mock import patch

from municipio.adapters import val_de_san_vicente as adapter_module
from municipio.adapters.val_de_san_vicente import (
    ARCHIVE_URL,
    ValDeSanVicenteAyuntamientoAdapter,
    _iso_date,
    parse_archive_page,
    parse_notice_detail,
)
from municipio.gestiona_board import BoardResult


def listing(title, slug, next_url=""):
    next_link = f'<a rel="next" href="{next_url}">Siguiente</a>' if next_url else ""
    return f'''<html><body><table><tr><td><a href="{ARCHIVE_URL}/{slug}">{title}</a></td></tr></table>{next_link}</body></html>'''


class FakeResponse:
    def __init__(self, text, url):
        self.text, self.url = text, url

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self, pages):
        self.pages = pages
        self.headers = {}
        self.calls = []

    def get(self, url, timeout):
        self.calls.append(url)
        return FakeResponse(*self.pages[url])


class ValDeSanVicenteTests(unittest.TestCase):
    def test_non_urbanism_notice_and_original_category(self):
        page = listing("Concentración Ganadera Val de San Vicente 2025", "concentracion-ganadera")
        rows, next_pages = parse_archive_page(page)
        self.assertEqual(next_pages, [])
        self.assertEqual(len(rows), 1)
        detail = '''<html><h1>Concentración Ganadera Val de San Vicente 2025</h1>
        <div class="com-content-article__body"><time datetime="2025-08-03">3 Agosto 2025</time>
        Actividad municipal para el sector ganadero.<a href="/_Descargas/aviso.pdf">Documento</a></div></html>'''
        row = parse_notice_detail(detail, rows[0])
        self.assertEqual(row["categoria"], "Bandos y anuncios")
        self.assertEqual(row["fecha_publicacion"], "2025-08-03")
        self.assertIn("ganadero", row["descripcion"])
        self.assertEqual(row["adjuntos"][0]["url"], "https://www.aytovaldesanvicente.es/_Descargas/aviso.pdf")

    def test_spanish_date_without_inventing_missing_date(self):
        self.assertEqual(_iso_date("10 Septiembre 2026"), "2026-09-10")
        self.assertIsNone(_iso_date("fecha no indicada"))

    def test_archive_pagination_and_union_with_shared_board(self):
        page2 = ARCHIVE_URL + "?limitstart=9"
        pages = {
            ARCHIVE_URL: (listing("Aviso de reunión informativa", "reunion", page2), ARCHIVE_URL),
            page2: (listing("Concentración Ganadera", "ganadera"), page2),
            ARCHIVE_URL + "/reunion": ("<h1>Aviso</h1><p>Texto</p>", ARCHIVE_URL + "/reunion"),
            ARCHIVE_URL + "/ganadera": ("<h1>Concentración</h1><p>Texto</p>", ARCHIVE_URL + "/ganadera"),
        }
        session = FakeSession(pages)
        board_result = BoardResult(
            board_url="https://aytovaldesanvicente.sedelectronica.es/board/",
            anuncios=[{"id": "gestiona-1", "titulo": "Aviso de reunión informativa", "url": "https://example.test/doc"}],
            clicks=1,
            truncated=False,
        )
        adapter = ValDeSanVicenteAyuntamientoAdapter("val-de-san-vicente")
        with patch.object(adapter_module, "read_board", return_value=board_result), patch.object(
            adapter_module.requests, "Session", return_value=session
        ):
            result = adapter.read_anuncios(board_result.board_url)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 5)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(len({row["id"] for row in result.anuncios}), 3)
        self.assertIn(page2, session.calls)
        self.assertEqual(
            {row["fuente_original"] for row in result.anuncios},
            {"gestiona", "web_municipal_bandos_anuncios"},
        )


if __name__ == "__main__":
    unittest.main()
