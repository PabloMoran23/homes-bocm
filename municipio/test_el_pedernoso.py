"""Deterministic parser and pagination checks for El Pedernoso's Gestiona board."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, date: str, category: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://elpedernoso.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Publicación municipal</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class ElPedernosoBoardTests(unittest.TestCase):
    def test_reads_mixed_notice_categories_across_all_pages(self):
        urban_id = "11111111-1111-4111-8111-111111111111"
        nonurban_id = "22222222-2222-4222-8222-222222222222"
        ajax_url = "../?x=next-page-token"
        first = (
            '<table><tbody>'
            + _row(urban_id, "Aprobación inicial del plan especial", "03/04/2025", "Urbanismo")
            + '</tbody></table>'
            + f'<a class="more_results" onclick="wicketAjaxGet(\'{ajax_url}\')">Más</a>'
        )
        second = '<ajax-response>' + _row(nonurban_id, "Convocatoria de empleo municipal", "05/04/2025", "Empleo") + '</ajax-response>'
        responses = [first, second]
        visited: list[str] = []

        def fake_fetch(request: urllib.request.Request) -> str:
            visited.append(request.full_url)
            return responses.pop(0)

        result = read_board(
            "https://elpedernoso.sedelectronica.es/board/",
            delay_s=0,
            fetch=fake_fetch,
            sleep=lambda _: None,
        )

        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertTrue(all(row["descripcion"] == "Descripción" for row in result.anuncios))
        self.assertEqual({row["titulo"] for row in result.anuncios}, {
            "Aprobación inicial del plan especial", "Convocatoria de empleo municipal"
        })
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Urbanismo", "Empleo"})
        self.assertEqual({row["fecha_publicacion"] for row in result.anuncios}, {"2025-04-03", "2025-04-05"})
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)


if __name__ == "__main__":
    unittest.main()
