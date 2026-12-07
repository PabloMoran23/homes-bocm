from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.benejuzar import (
    ARCHIVE_URL,
    BenejuzarAyuntamientoAdapter,
    parse_archive_page,
    read_archive,
)
from municipio.gestiona_board import BoardResult


class BenejuzarAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        notice = {
            "id": "gestiona-stable-1",
            "titulo": "CONVOCATORIA DE EMPLEO",
            "categoria": "Anuncios",
            "procedimiento": "Selecciones de Personal",
            "url": "https://benejuzar.sedelectronica.es/preview-document/example",
        }
        board = BoardResult("https://benejuzar.sedelectronica.es/board/", [notice], 0, False)
        adapter = BenejuzarAyuntamientoAdapter("benejuzar")
        with patch("municipio.adapters.benejuzar.read_board", return_value=board), patch(
            "municipio.adapters.benejuzar.read_archive", return_value=([], 1, False)
        ):
            result = adapter.read_anuncios(board.board_url)
        self.assertEqual([notice], result.anuncios)
        self.assertFalse(result.truncated)

    def test_archive_pagination_collects_both_pages(self):
        pages = {
            ARCHIVE_URL: '<div class="fw-text-box"><a href="/wp-content/uploads/bando.pdf">Bando de empleo</a><a class="next page-numbers" href="?paged=2">Siguiente</a></div>',
            "https://benejuzar.es/administracion/bandos-y-ordenanzas/?paged=2": '<div class="fw-text-box"><a href="/wp-content/uploads/reglamento.pdf">Reglamento municipal</a></div>',
        }
        fetched: list[str] = []

        def fetch(url: str) -> str:
            fetched.append(url)
            return pages[url]

        rows, page_count, truncated = read_archive(fetch)
        self.assertEqual(2, page_count)
        self.assertFalse(truncated)
        self.assertEqual(2, len(rows))
        self.assertEqual(2, len(fetched))
        self.assertEqual({"Bando de empleo", "Reglamento municipal"}, {row["titulo"] for row in rows})

    def test_archive_ids_are_stable_and_links_absolute(self):
        page = '<div class="fw-text-box"><a href="/files/ordenanza.pdf">Ordenanza</a></div>'
        first, _ = parse_archive_page(page, ARCHIVE_URL)
        second, _ = parse_archive_page(page, ARCHIVE_URL)
        self.assertEqual(first[0]["id"], second[0]["id"])
        self.assertEqual("https://benejuzar.es/files/ordenanza.pdf", first[0]["adjuntos"][0])


if __name__ == "__main__":
    unittest.main()
