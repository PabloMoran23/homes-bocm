"""Deterministic parser coverage for Medina de Pomar's Gestiona board."""

from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://medinadepomar.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, published: str) -> str:
    return f'''
    <tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-2026/01</td>
    <td class="class_folderName">Anuncios generales</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Publicación municipal</td>
    <td class="class_dateFrom">{published}</td></tr>'''


class MedinaDePomarBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_next_page(self) -> None:
        first = (
            "<html><table>"
            + row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo", "02/12/2026")
            + "</table><div class=\"more_results\"><button onclick=\"wicketAjaxGet('../?page=2')\">Más</button></div></html>"
        )
        second = "<html><table>" + row(
            "00000000-0000-0000-0000-000000000002", "Aprobación de ordenanza", "Normativa", "01/12/2026"
        ) + "</table></html>"
        requests: list[str] = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(item for item in result.anuncios if item["titulo"] == "Convocatoria de empleo")
        self.assertEqual(employment["categoria"], "Empleo")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-02")
        self.assertTrue(employment["url"].startswith("https://medinadepomar.sedelectronica.es/preview-document/"))

    def test_stable_ids_for_same_source_document(self) -> None:
        markup = "<html><table>" + row(
            "00000000-0000-0000-0000-000000000003", "Aviso", "Anuncios", "03/12/2026"
        ) + "</table></html>"
        result = read_board(BOARD, fetch=lambda _: markup, sleep=lambda _: None)
        self.assertEqual(result.anuncios[0]["id"], read_board(
            BOARD, fetch=lambda _: markup, sleep=lambda _: None
        ).anuncios[0]["id"])


if __name__ == "__main__":
    unittest.main()
