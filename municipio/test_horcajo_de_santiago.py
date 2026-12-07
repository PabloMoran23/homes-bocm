"""Parser coverage for the official Horcajo Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str, procedure: str, day: int) -> str:
    return f'''
    <tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-{document_id}</td>
    <td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Public notice description</td>
    <td class="class_dateFrom">0{day}/12/2026</td>
    <td class="class_endDate">20/12/2026</td>
    <td><a href="/board/preview-document/{document_id}">Document</a></td></tr>
    '''


class HorcajoDeSantiagoBoardTests(unittest.TestCase):
    board = "https://horcajodesantiago.sedelectronica.es/board/"

    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self):
        first = '<table>' + _row(
            "00000000-0000-0000-0000-000000000001",
            "Convocatoria de empleo público",
            "Recursos humanos",
            "Selección de personal",
            1,
        ) + "</table>"
        rows = read_board(self.board, fetch=lambda request: first, delay_s=0)
        self.assertEqual(len(rows.anuncios), 1)
        notice = rows.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["categoria"], "Recursos humanos")
        self.assertEqual(notice["procedimiento"], "Selección de personal")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-01")
        self.assertTrue(notice["url"].startswith(self.board))

    def test_follows_all_pages_without_category_filtering(self):
        first_id = "00000000-0000-0000-0000-000000000002"
        second_id = "00000000-0000-0000-0000-000000000003"
        first = (
            '<div id="boardPager"><table>'
            + _row(first_id, "Licitación de suministro", "Contratación", "Licitaciones", 2)
            + '</table><a class="more_results" href="#" '
            'onclick="wicketAjaxGet(\'/board/page-2\');">Mostrar más</a></div>'
        )
        second = '<table>' + _row(
            second_id, "Aprobación de ordenanza", "Normativa", "Ordenanzas", 3
        ) + "</table>"
        visited: list[str] = []

        def fake_fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(self.board, fetch=fake_fetch, delay_s=0)
        self.assertEqual(len(visited), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(
            {notice["categoria"] for notice in result.anuncios},
            {"Contratación", "Normativa"},
        )
        self.assertEqual(
            {notice["fecha_publicacion"] for notice in result.anuncios},
            {"2026-12-02", "2026-12-03"},
        )


if __name__ == "__main__":
    unittest.main()
