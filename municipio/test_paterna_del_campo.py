"""Deterministic regression tests for Paterna del Campo's Gestiona board."""

from __future__ import annotations

import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request

from municipio.adapters.paterna_del_campo import PaternaDelCampoAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD = "https://paternadelcampo.sedelectronica.es/board/"


def _row(document_id: str, title: str, category: str, date: str) -> str:
    return f"""<tr>
      <td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>"""


def _page(row: str, more_url: str | None = None) -> str:
    more = f'<a class="more_results" onclick="wicketAjaxGet(\'{more_url}\')">Más</a>' if more_url else ""
    return f'<table class="board"><tbody>{row}</tbody></table>{more}'


class PaternaDelCampoBoardTests(unittest.TestCase):
    def test_reads_all_categories_and_follows_multiple_pages(self) -> None:
        pages = {
            BOARD: _page(
                _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo", "04/12/2026"),
                "../page-two",
            ),
            "https://paternadelcampo.sedelectronica.es/page-two": _page(
                _row("00000000-0000-0000-0000-000000000002", "Bando de festejos", "Bandos", "03/12/2026"),
                "../page-three",
            ),
            "https://paternadelcampo.sedelectronica.es/page-three": _page(
                _row("00000000-0000-0000-0000-000000000003", "Modificación urbanística", "Urbanismo", "02/12/2026")
            ),
        }
        visited: list[str] = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return pages[request.full_url]

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)

        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(visited), 3)
        self.assertEqual(
            [row["titulo"] for row in result.anuncios],
            ["Convocatoria de empleo", "Bando de festejos", "Modificación urbanística"],
        )
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(result.anuncios[1]["categoria"], "Bandos")
        self.assertEqual(result.anuncios[2]["url"], "https://paternadelcampo.sedelectronica.es/preview-document/00000000-0000-0000-0000-000000000003")

    def test_unavailable_homepage_keeps_board_rows_and_marks_partial(self) -> None:
        board_result = BoardResult(BOARD, [{"id": "stable-1", "titulo": "Edicto de cobranza"}], 0, False)
        adapter = PaternaDelCampoAyuntamientoAdapter("paterna-del-campo")
        with (
            patch("municipio.adapters.paterna_del_campo.read_board", return_value=board_result),
            patch(
                "municipio.adapters.paterna_del_campo.fetch_text",
                side_effect=HTTPError("https://paternadelcampo.sedelectronica.es/", 302, "Found", {}, None),
            ),
        ):
            result = adapter.read_anuncios(BOARD)

        self.assertEqual([row["id"] for row in result.anuncios], ["stable-1"])
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
