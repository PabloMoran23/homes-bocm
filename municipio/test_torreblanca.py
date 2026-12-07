"""Deterministic tests for Torreblanca's shared Gestiona board configuration."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://torreblanca.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">Procedimiento ordinario</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción de {title}</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class TorreblancaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_absolute_document_url(self):
        page = _row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "Bolsa de empleo", "Empleo", "02/12/2026")
        row = parse_rows(page, BOARD)[0]
        self.assertEqual(row["titulo"], "Bolsa de empleo")
        self.assertEqual(row["categoria"], "Empleo")
        self.assertEqual(row["fecha_publicacion"], "2026-12-02")
        self.assertEqual(row["expediente"], "EXP-1")
        self.assertEqual(row["procedimiento"], "Procedimiento ordinario")
        self.assertEqual(row["url"], "https://torreblanca.sedelectronica.es/preview-document/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")

    def test_reads_more_than_one_page_and_returns_union(self):
        first_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        second_id = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
        first = (_row(first_id, "Bolsa de empleo", "Empleo", "02/12/2026") +
                 '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/board/page2\')">Mostrar más</a>')
        second = _row(second_id, "Aprobación de presupuesto", "Hacienda", "03/12/2026")
        requests: list[str] = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requests, [BOARD, "https://torreblanca.sedelectronica.es/board/page2"])


if __name__ == "__main__":
    unittest.main()
