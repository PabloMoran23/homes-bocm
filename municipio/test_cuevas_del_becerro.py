"""Deterministic parser coverage for the Cuevas del Becerro Gestiona board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://cuevasdelbecerro.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP/1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class CuevasDelBecerroBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_metadata(self):
        page = row(
            "11111111-1111-1111-1111-111111111111",
            "Acta del pleno",
            "Órganos de gobierno",
            "Convocatoria de El Pleno",
            "03/12/2026",
        )
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        notice = records[0]
        self.assertEqual(notice["categoria"], "Órganos de gobierno")
        self.assertEqual(notice["procedimiento"], "Convocatoria de El Pleno")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertEqual(
            notice["url"],
            "https://cuevasdelbecerro.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111",
        )

    def test_reader_follows_multiple_pages(self):
        first = row(
            "11111111-1111-1111-1111-111111111111",
            "Bando de prueba",
            "Anuncios",
            "Información pública",
            "01/12/2026",
        ) + '''<a class="more_results" href="#" onclick="wicketAjaxGet('../?x=next')">Más publicaciones</a>'''
        second = row(
            "22222222-2222-2222-2222-222222222222",
            "Acta del pleno",
            "Órganos de gobierno",
            "Convocatoria de El Pleno",
            "02/12/2026",
        )
        calls: list[Request] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 2)
        self.assertEqual(
            {notice["documento_id"] for notice in result.anuncios},
            {"11111111-1111-1111-1111-111111111111", "22222222-2222-2222-2222-222222222222"},
        )


if __name__ == "__main__":
    unittest.main()
