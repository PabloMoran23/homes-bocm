from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.creixell import (
    CreixellAyuntamientoAdapter,
    PLANNING_URL,
    parse_planning,
    parse_publications,
)
from municipio.gestiona_board import BoardResult


class _Response:
    def __init__(self, text: str, url: str):
        self.text = text
        self.url = url

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self, pages):
        self.pages = pages
        self.headers = {}
        self.visited = []

    def get(self, url, timeout):
        self.visited.append(url)
        return _Response(self.pages[url], url)


class CreixellParserTests(unittest.TestCase):
    def test_publications_keep_non_urbanism_notices_and_absolute_attachments(self):
        page = '''<html><div id="content-core"><div class="item">
          <h2 class="headline"><a href="/ajuntament/anuncis-i-publicacions/decret-llista">Decret de llista provisional d'admesos</a></h2>
          <p>Resolució relativa a una convocatòria de personal.</p>
          <a href="/ajuntament/anuncis-i-publicacions/llista.pdf">Descarrega el document</a>
        </div></div></html>'''
        rows, next_url = parse_publications(page)
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        self.assertIn("decret-llista", rows[0]["url"])
        self.assertEqual(rows[0]["titulo"], "Decret de llista provisional d'admesos")
        self.assertEqual(rows[0]["adjuntos"], ["https://www.creixell.cat/ajuntament/anuncis-i-publicacions/llista.pdf"])
        self.assertTrue(rows[0]["id"].startswith("creixell-web-"))

    def test_archive_pagination_is_followed_and_union_deduplicated(self):
        first_url = "https://www.creixell.cat/ajuntament/anuncis-i-publicacions"
        second_url = first_url + "?b_start:int=12"
        page1 = '''<div id="content-core"><div class="item"><h2><a href="/ajuntament/anuncis-i-publicacions/decret-1">Decret municipal</a></h2></div></div>
                   <a rel="next" href="?b_start:int=12">Següent</a>'''
        page2 = '''<div id="content-core"><div class="item"><h2><a href="/ajuntament/anuncis-i-publicacions/acta-2">Acta de ple</a></h2></div></div>'''
        session = _Session({first_url: page1, second_url: page2})
        shared_board = BoardResult(
            board_url="https://creixell.eadministracio.cat/board/",
            anuncios=[{"id": "gestiona-example", "titulo": "Edicte de padró", "url": "https://creixell.eadministracio.cat/preview-document/example"}],
            clicks=2, truncated=False,
        )
        adapter = CreixellAyuntamientoAdapter("creixell")
        with patch("municipio.adapters.creixell.read_board", return_value=shared_board), \
             patch("municipio.adapters.creixell.requests.Session", return_value=session):
            result = adapter.read_anuncios(shared_board.board_url)
        self.assertEqual(session.visited, [first_url, second_url])
        self.assertEqual(len(result.anuncios), 3)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)

    def test_planning_page_produces_official_poum_record(self):
        page = '''<h1>Anuncis oficials - Avanç del POUM</h1>
                  <a href="https://www.creixell.cat/arees/urbanisme/anunci-bop-tarragona.pdf">Anunci BOP</a>'''
        row = parse_planning(page)[0]
        self.assertEqual(row["url"], PLANNING_URL)
        self.assertEqual(row["codigo_ine"], "43050")
        self.assertIsNone(row["fecha_publicacion"])
        self.assertEqual(row["documentos_oficiales"][0]["url"], "https://www.creixell.cat/arees/urbanisme/anunci-bop-tarragona.pdf")


if __name__ == "__main__":
    unittest.main()
