"""Deterministic tests for the shared Gestiona reader used by Taboadela."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://taboadela.sedelectronica.gal/board/"


def row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name">{title}</td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedemento Xenérico</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Publicación municipal</td>
<td class="class_dateFrom">02/12/2026</td>
<td><a href="https://taboadela.sedelectronica.gal/preview-document/{doc_id}">Ver</a></td></tr>'''


class TaboadelaBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_official_metadata(self):
        parsed = parse_rows(row("00000000-0000-0000-0000-000000000001", "Convocatoria de emprego", "Emprego Público"), BOARD)
        self.assertEqual(len(parsed), 1)
        notice = parsed[0]
        self.assertEqual(notice["titulo"], "Convocatoria de emprego")
        self.assertEqual(notice["categoria"], "Emprego Público")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertEqual(notice["expediente"], "EXP-1")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_reader_follows_all_exposed_pages_and_deduplicates(self):
        first_url = "https://taboadela.sedelectronica.gal/next"
        page1 = row("00000000-0000-0000-0000-000000000001", "Anuncio de emprego", "Emprego Público") + (
            '<a class="more_results" href="#" onclick="wicketAjaxGet(\'../next\',null,null)">Mostrar máis</a>'
        )
        page2 = row("00000000-0000-0000-0000-000000000002", "Subvención cultural", "Axudas e Subvencións")
        visited = []

        def fake_fetch(request: urllib.request.Request) -> str:
            visited.append(request.full_url)
            return page1 if len(visited) == 1 else page2

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(visited, [BOARD, first_url])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Anuncio de emprego", "Subvención cultural"])
        self.assertEqual(result.anuncios[1]["categoria"], "Axudas e Subvencións")


if __name__ == "__main__":
    unittest.main()
