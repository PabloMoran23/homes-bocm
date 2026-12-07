"""Deterministic tests for Xaló's Gestiona notice board contract."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procés</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Text</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class XaloBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_next_page(self):
        board = "https://xalo.sedelectronica.es/board/"
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("11111111-1111-1111-1111-111111111111", "Convocatòria de personal", "Ocupació", "02/12/2026")
            + '</table><a class="more_results" onclick="wicketAjaxGet(\'?next=page2\')">Mostrar más</a>'
        )
        second = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("22222222-2222-2222-2222-222222222222", "Aprovació d'ordenança", "Edictes", "03/12/2026")
            + "</table>"
        )
        pages = {board: first, "https://xalo.sedelectronica.es/board/?next=page2": second}

        def fetch(request: Request) -> str:
            return pages[request.full_url]

        result = read_board(board, fetch=fetch, delay_s=0)

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if row["titulo"] == "Convocatòria de personal")
        self.assertEqual(employment["categoria"], "Ocupació")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-02")
        self.assertEqual(employment["url"], "https://xalo.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111")


if __name__ == "__main__":
    unittest.main()
