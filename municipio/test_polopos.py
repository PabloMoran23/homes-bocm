from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


BOARD = "https://polopos.sedelectronica.es/board/"


def row(document_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="/preview-document/{document_id}">Ver</a></td></tr>'''


class PoloposBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self) -> None:
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        initial = (
            '<table>' + row(first_id, "Bases de selección de personal", "Empleo Público", "04/12/2026")
            + '</table><a class="more_results" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        second = '<table>' + row(second_id, "Aprobación de ordenanza", "Normativa", "03/12/2026") + '</table>'
        visited: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            visited.append(request.full_url)
            if request.full_url == BOARD:
                return initial
            if request.full_url.endswith("/next"):
                return second
            self.fail(f"Unexpected URL: {request.full_url}")

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(visited, [BOARD, "https://polopos.sedelectronica.es/next"])
        by_title = {item["titulo"]: item for item in result.anuncios}
        self.assertEqual(by_title["Bases de selección de personal"]["categoria"], "Empleo Público")
        self.assertEqual(by_title["Bases de selección de personal"]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(by_title["Aprobación de ordenanza"]["url"],
                         "https://polopos.sedelectronica.es/preview-document/" + second_id)
        self.assertTrue(all(item["id"].startswith("gestiona-") for item in result.anuncios))


if __name__ == "__main__":
    unittest.main()
