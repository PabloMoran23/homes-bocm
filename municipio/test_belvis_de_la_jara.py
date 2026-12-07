"""Deterministic tests for Belvís de la Jara's Gestiona notice source."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://belvisdelajara.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_folderName">Archivo</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Descripción</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class GestionaNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = _row(
            "00000000-0000-0000-0000-000000000001",
            "Anuncio de subvención",
            "Ayudas y Subvenciones",
            "05/11/2026",
        )
        [notice] = parse_rows(page, BOARD)
        self.assertEqual(notice["titulo"], "Anuncio de subvención")
        self.assertEqual(notice["categoria"], "Ayudas y Subvenciones")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-05")
        self.assertEqual(notice["url"], BOARD.replace("/board/", "/preview-document/00000000-0000-0000-0000-000000000001"))

    def test_reader_collects_multiple_pages(self):
        first = (
            '<table><tbody>'
            + _row("00000000-0000-0000-0000-000000000001", "Primero", "Anuncios", "01/11/2026")
            + '</tbody></table><a class="more_results" href="/next" '
            "onclick=\"wicketAjaxGet('/next', null, null, null, null); return false;\">Más</a>"
        )
        second = '<table><tbody>' + _row(
            "00000000-0000-0000-0000-000000000002", "Segundo", "Empleo", "02/11/2026"
        ) + "</tbody></table>"
        seen: list[str] = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _delay: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Primero", "Segundo"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(seen, [BOARD, "https://belvisdelajara.sedelectronica.es/next"])


if __name__ == "__main__":
    unittest.main()
