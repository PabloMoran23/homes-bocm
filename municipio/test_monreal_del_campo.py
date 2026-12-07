"""Deterministic parser coverage for Monreal del Campo's Gestiona board."""

from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://monrealdelcampo.sedelectronica.es/board/"


def row(doc_id: str, title: str, folder: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://monrealdelcampo.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{folder}</td>
      <td class="class_folderName">Información pública</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">Publicación oficial municipal</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class MonrealDelCampoBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_paginates(self) -> None:
        # A non-urbanism employment notice verifies the reader does not filter
        # by subject; the second response simulates the next exposed page.
        first = (
            '<table><tbody>'
            + row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "Convocatoria de empleo público", "12/2026", "03/12/2026")
            + '</tbody></table>'
            + '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = (
            '<table><tbody>'
            + row("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "Aprobación inicial del planeamiento", "13/2026", "04/12/2026")
            + '</tbody></table>'
        )
        responses = [first, second]
        requested: list[str] = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return responses.pop(0)

        result = read_board(BOARD, fetch=fetch, delay_s=0)

        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {item["titulo"]: item for item in result.anuncios}
        employment = by_title["Convocatoria de empleo público"]
        self.assertEqual(employment["categoria"], "Anuncios")
        self.assertEqual(employment["procedimiento"], "Información pública")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-03")
        self.assertEqual(
            employment["url"],
            "https://monrealdelcampo.sedelectronica.es/preview-document/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
        )
        self.assertIn("Aprobación inicial del planeamiento", by_title)


if __name__ == "__main__":
    unittest.main()
