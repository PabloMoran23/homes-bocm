from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.gestiona_board import BoardResult
from municipio.adapters.villanueva_del_fresno import (
    LEGACY_BOARD_URL,
    parse_legacy_board,
    VillanuevaDelFresnoAyuntamientoAdapter,
)


class VillanuevaDelFresnoAdapterTests(unittest.TestCase):
    def test_parses_non_urbanism_archived_notice_and_attachment(self):
        page = '''<html><body><a href="ver.php?pag=243">12-09-2019 . BASES DE EMPLEO</a></body></html>'''
        atom = '''<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">
          <entry><title>BASES DE EMPLEO</title><id>tag:dip-badajoz.es,2019-09-12:243</id>
            <link rel="alternate" href="https://villanuevadelfresno.es/ver_txt.php?pag=243"/>
            <category term="Empleo"/><content type="html">12-09-2019
              &lt;a href="https://villanuevadelfresno.es/repositorio/bases.pdf"&gt;Bases&lt;/a&gt;
            </content>
          </entry></feed>'''
        [notice] = parse_legacy_board(page, atom)
        self.assertIn("empleo", notice["titulo"].lower())
        self.assertEqual("2019-09-12", notice["fecha_publicacion"])
        self.assertEqual("Empleo", notice["categoria"])
        self.assertEqual("https://villanuevadelfresno.es/repositorio/bases.pdf", notice["adjuntos"][0]["url"])
        self.assertTrue(notice["url"].startswith("https://"))

    def test_unions_paginated_gestiona_capture_with_legacy_archive(self):
        page = '''<a href="ver.php?pag=243">12-09-2019 . Bases empleo</a>'''
        atom = '''<feed xmlns="http://www.w3.org/2005/Atom"><entry>
          <title>Bases empleo</title><id>tag:dip-badajoz.es,2019-09-12:243</id>
          <link rel="alternate" href="https://villanuevadelfresno.es/ver.php?pag=243"/>
          <content>12-09-2019</content></entry></feed>'''
        paginated_board = BoardResult(
            board_url="https://villanuevadelfresno.sedelectronica.es/board/",
            anuncios=[
                {"id": "gestiona-first", "titulo": "Bando municipal"},
                {"id": "gestiona-second", "titulo": "Bases empleo", "fecha_publicacion": "2019-09-12"},
            ],
            clicks=1,
            truncated=False,
        )
        adapter = VillanuevaDelFresnoAyuntamientoAdapter("villanueva-del-fresno")
        with patch("municipio.adapters.villanueva_del_fresno.read_board", return_value=paginated_board), \
             patch("municipio.adapters.villanueva_del_fresno._fetch_official",
                   side_effect=lambda url: page if url == LEGACY_BOARD_URL else atom):
            result = adapter.read_anuncios(paginated_board.board_url)
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual(2, len(result.anuncios))
        self.assertEqual(2, len({row["id"] for row in result.anuncios}))


if __name__ == "__main__":
    unittest.main()
