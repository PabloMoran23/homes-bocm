"""Deterministic tests for the Funes Gestiona announcements capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://funes.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str, expediente: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://funes.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">Descripción original</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def _page(*rows: str, more: str = "") -> str:
    return '<table class="AdvertisementBoardListPanel">' + "".join(rows) + "</table>" + more


class FunesGestionaBoardTests(unittest.TestCase):
    def test_keeps_general_notice_and_original_metadata(self) -> None:
        html = _page(_row("00000000-0000-0000-0000-000000000001", "Bando de sorteo", "27/11/2026", "1115/2026"))
        result = read_board(BOARD, fetch=lambda request: html, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Bando de sorteo")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-27")
        self.assertEqual(notice["expediente"], "1115/2026")
        self.assertEqual(notice["url"], "https://funes.sedelectronica.es/preview-document/00000000-0000-0000-0000-000000000001")

    def test_reads_all_pages_and_deduplicates_rows(self) -> None:
        more_first = '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Más publicaciones</a>'
        first = _page(_row("00000000-0000-0000-0000-000000000001", "Aviso A", "01/11/2026", "A/1"), more=more_first)
        second = _page(
            _row("00000000-0000-0000-0000-000000000001", "Aviso A", "01/11/2026", "A/1"),
            _row("00000000-0000-0000-0000-000000000002", "Oferta empleo", "02/11/2026", "B/2"),
        )
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(calls, [BOARD, "https://funes.sedelectronica.es/next-page"])
        self.assertEqual(result.anuncios[1]["titulo"], "Oferta empleo")


if __name__ == "__main__":
    unittest.main()
