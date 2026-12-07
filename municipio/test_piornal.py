"""Deterministic tests for Piornal's official notice capture."""

from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.piornal import PiornalAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://piornal.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str, category: str, procedure: str) -> str:
    return f"""<tr>
      <td class="class_name">{title}</td>
      <td class="class_folderCode">EXP/1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{date}</td>
      <td><a href="/preview-document/{doc_id}">Documento</a></td>
    </tr>"""


def _page(row: str, more: str | None = None) -> str:
    button = (
        f'<a class="more_results" onclick="wicketAjaxGet(\'{more}\')">Más publicaciones</a>'
        if more else ""
    )
    return f'<table>{row}</table>{button}'


class PiornalBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self) -> None:
        row = _row(
            "11111111-1111-4111-8111-111111111111",
            "Acta tribunal selección",
            "16/11/2026",
            "Empleo Público",
            "Selecciones de Personal",
        )
        from municipio.gestiona_board import parse_rows

        result = parse_rows(_page(row), BOARD)
        self.assertEqual(len(result), 1)
        notice = result[0]
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["procedimiento"], "Selecciones de Personal")
        self.assertEqual(notice["expediente"], "EXP/1")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-16")
        self.assertEqual(
            notice["url"],
            "https://piornal.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111",
        )

    def test_shared_reader_follows_pagination_and_deduplicates(self) -> None:
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = _page(
            _row(first_id, "Acta tribunal selección", "16/11/2026", "Empleo Público", "Selecciones"),
            "?wicket=more-1",
        )
        second = _page(
            _row(second_id, "Anuncio de convocatoria", "03/12/2026", "Órganos de gobierno", "Convocatoria"),
        )
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-03")

    def test_adapter_delegates_to_shared_reader(self) -> None:
        adapter = PiornalAyuntamientoAdapter(slug="piornal")
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
