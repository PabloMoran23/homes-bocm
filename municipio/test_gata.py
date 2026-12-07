from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.gata import ARCHIVE_URL, GataAyuntamientoAdapter, parse_archive_page
from municipio.gestiona_board import BoardResult


PAGE_ONE = """<!doctype html><div class="itemContainer">
<h3 class="catItemTitle"><a href="/index.php/inicio/noticias-y-tablon-de-anuncios/item/200-bando">Bando de alcaldía</a></h3>
<div class="catItemIntroText"><p>Corte temporal de agua en el municipio.</p></div>
</div><a href="/index.php/inicio/noticias-y-tablon-de-anuncios?start=14">Siguiente</a>"""
PAGE_TWO = """<!doctype html><div class="itemContainer">
<h3 class="catItemTitle"><a href="/index.php/inicio/noticias-y-tablon-de-anuncios/item/199-urbanismo">Aprobación inicial del plan</a></h3>
<div class="catItemIntroText"><p>Información pública del plan especial.</p></div>
</div>"""


class _Response:
    def __init__(self, url: str, body: str):
        self.url = url
        self.text = body
        self.content = body.encode()

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self):
        self.headers = {}
        self.urls = []

    def get(self, url, timeout):
        self.urls.append(url)
        if "start=14" in url:
            return _Response(url, PAGE_TWO)
        return _Response(url, PAGE_ONE)


class GataArchiveTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        rows, _ = parse_archive_page(PAGE_ONE, ARCHIVE_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bando de alcaldía")
        self.assertEqual(rows[0]["id"], "gata-web-notice-200")

    def test_all_archive_pages_are_read(self):
        session = _Session()
        board_result = BoardResult(
            board_url="https://gata.sedelectronica.es/board/",
            anuncios=[{"id": "gestiona-example", "titulo": "Convocatoria de pleno"}],
            clicks=0,
            truncated=False,
        )
        adapter = GataAyuntamientoAdapter("gata")
        with patch("municipio.adapters.gata.read_board", return_value=board_result), patch(
            "municipio.adapters.gata.requests.Session", return_value=session
        ):
            result = adapter.read_anuncios("https://gata.sedelectronica.es/board/")
        self.assertEqual(len(session.urls), 2)
        self.assertTrue(any("start=14" in url for url in session.urls))
        self.assertEqual({row["id"] for row in result.anuncios}, {
            "gestiona-example", "gata-web-notice-200", "gata-web-notice-199"
        })
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
