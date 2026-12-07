"""Deterministic parser and pagination coverage for Ahigal's Gestiona board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.ahigal import AhigalAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://aytoahigal.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        f'<td class="class_folderCode">{doc_id[:8]}</td>'
        f'<td class="class_folderName">Tablón municipal</td>'
        f'<td class="class_boardCategory">{category}</td>'
        f'<td class="class_description">Publicado para información pública</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class AhigalBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_keeps_source_metadata(self):
        html = row("00000000-0000-4000-8000-000000000001", "Acta del pleno", "Órganos de gobierno", "04/12/2026")
        records = AhigalAyuntamientoAdapter("ahigal").read_anuncios
        from municipio.gestiona_board import parse_rows

        parsed = parse_rows(html, BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Acta del pleno")
        self.assertEqual(parsed[0]["categoria"], "Órganos de gobierno")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-04")
        self.assertTrue(parsed[0]["id"].startswith("gestiona-"))
        self.assertTrue(callable(records))

    def test_reader_follows_next_page_and_unions_rows(self):
        first_url = "/board/?wicket=ajax&page=2"
        pages = [
            row("00000000-0000-4000-8000-000000000001", "Bases de empleo", "Empleo", "01/12/2026")
            + f'<a class="more_results" onclick="wicketAjaxGet(\'{first_url}\')">Más</a>',
            row("00000000-0000-4000-8000-000000000002", "Acta del pleno", "Órganos de gobierno", "02/12/2026"),
        ]
        requests: list[str] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request.full_url)
            return pages.pop(0)

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({item["titulo"] for item in result.anuncios}, {"Bases de empleo", "Acta del pleno"})


if __name__ == "__main__":
    unittest.main()
