from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.cella import (
    CellaAyuntamientoAdapter,
    parse_bandos_post,
    read_bandos_archive,
)
from municipio.gestiona_board import BoardResult


def post(post_id: int, title: str, url: str, date: str, content: str = "") -> dict:
    return {
        "id": post_id,
        "link": url,
        "date_gmt": date,
        "title": {"rendered": title},
        "content": {"rendered": content},
    }


class CellaBandosTests(unittest.TestCase):
    def test_normalizes_non_urbanism_notice_and_attachment(self):
        record = parse_bandos_post(post(
            1,
            "Bando: horarios de piscina",
            "https://www.cella.es/2026/06/horarios-piscina/",
            "2026-06-08T10:00:00",
            '<p>Horario de apertura de la piscina municipal.</p><a href="/wp-content/uploads/horarios.pdf">Descargar horario</a>',
        ))

        self.assertIsNotNone(record)
        assert record is not None
        self.assertEqual(record["categoria"], "Bandos")
        self.assertEqual(record["fecha_publicacion"], "2026-06-08")
        self.assertEqual(record["descripcion"], "Horario de apertura de la piscina municipal. Descargar horario")
        self.assertEqual(record["adjuntos"][0]["url"], "https://www.cella.es/wp-content/uploads/horarios.pdf")
        self.assertTrue(record["id"].startswith("cella-bandos-"))

    def test_reads_all_archive_pages(self):
        pages = {
            1: ([post(1, "Aviso piscina", "https://www.cella.es/aviso-piscina/", "2026-06-08T10:00:00")], 2),
            2: ([post(2, "Ayuda cultural", "https://www.cella.es/ayuda-cultural/", "2026-06-09T10:00:00")], 2),
        }
        visited: list[int] = []

        def fetch(page: int):
            visited.append(page)
            return pages[page]

        rows, count, truncated = read_bandos_archive(fetch_json=fetch)

        self.assertEqual(visited, [1, 2])
        self.assertEqual(count, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["titulo"] for row in rows], ["Aviso piscina", "Ayuda cultural"])

    def test_union_uses_shared_gestiona_reader_and_marks_partial_sources(self):
        board_row = {"id": "gestiona-x", "url": "https://cella.sedelectronica.es/preview-document/x", "titulo": "Edicto"}
        web_row = {"id": "cella-bandos-y", "url": "https://www.cella.es/bando/", "titulo": "Bando"}
        adapter = CellaAyuntamientoAdapter("cella", {})
        with patch("municipio.adapters.cella.read_board", return_value=BoardResult(
            "https://cella.sedelectronica.es/board/", [board_row], 2, False
        )) as shared, patch("municipio.adapters.cella.read_bandos_archive", return_value=([web_row], 3, True)):
            result = adapter.read_anuncios("https://cella.sedelectronica.es/board/")

        shared.assert_called_once()
        self.assertEqual({row["id"] for row in result.anuncios}, {"gestiona-x", "cella-bandos-y"})
        self.assertEqual(result.clicks, 4)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
