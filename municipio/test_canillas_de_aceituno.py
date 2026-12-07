"""Deterministic tests for the Canillas de Aceituno municipal board setup."""
from __future__ import annotations

import urllib.request
import unittest

from municipio.gestiona_board import read_board


BOARD = "https://canillasdeaceituno.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
<td class="class_folderCode">EXP-1</td>
<td class="class_folderName">Tablón municipal</td>
<td class="class_boardCategory">{category}</td>
<td class="class_description">Descripción</td>
<td class="class_dateFrom">{date}</td>
<td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class CanillasBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_following_page(self) -> None:
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        page1 = f'''<table>{_row(first_id, "BANDO DE FIESTAS", "Bandos", "01/12/2026")}</table>
<a class="more_results" id="more1" href="/next?page=2" wicketAjaxGet('/next?page=2')>Mostrar más</a>'''
        page2 = f'''<table>{_row(second_id, "ACTA DE SELECCIÓN", "Empleo Público", "02/12/2026")}</table>'''
        seen: list[str] = []

        def fake_fetch(request: urllib.request.Request) -> str:
            seen.append(request.full_url)
            return page1 if len(seen) == 1 else page2

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)

        self.assertEqual(len(seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "BANDO DE FIESTAS")
        self.assertEqual(notice["categoria"], "Bandos")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-01")
        self.assertEqual(
            notice["url"],
            f"https://canillasdeaceituno.sedelectronica.es/preview-document/{first_id}",
        )
        self.assertTrue(result.anuncios[1]["id"].startswith("gestiona-"))


if __name__ == "__main__":
    unittest.main()
